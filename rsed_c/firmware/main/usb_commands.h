// The commands of the detect app. The protocol is at the top of detect.cc.
#pragma once

static constexpr uint32_t kCmdInfo = 1, kCmdReset = 4, kCmdAudio = 5, kCmdMel = 6, kCmdModel = 7;
static constexpr uint32_t kCmdConfig = 10, kCmdLive = 11, kCmdTest = 13;
static constexpr uint32_t kCmdWifi = 14, kCmdLog = 15, kCmdMqtt = 16;

// What the PC sends and what it gets back. The analysis has its own buffers.
static constexpr size_t kUsbBytes = kWin * sizeof(int16_t);
static uint8_t* g_usb_data;        // kUsbBytes, PSRAM

static void drain(uint32_t n)
{
    static uint8_t sink[512];
    for (uint32_t i = 0; i < n && !g_usb_lost; i += sizeof sink) {
        read_exact(sink, n - i > sizeof sink ? sizeof sink : n - i);
    }
}

static void on_config(uint32_t n, uint32_t flags)
{
    uint32_t status = 0;
    if (n == sizeof(MicConfig)) {
        MicConfig config;
        read_exact(&config, sizeof config);
        if (g_usb_lost) return;
        bool ok = false;
        if (config_ok(config)) on_analysis([&] { ok = apply_config(config); });
        status = !config_ok(config) ? 1 : !ok ? 2 : (flags & 1) && !settings_write("mic", &config, sizeof config) ? 3 : 0;
    } else if (n) {
        drain(n);
        status = 1;
    }
    write_exact("RSCF", 4);
    write_u32(status);
    write_exact(&g_mic, sizeof g_mic);
}

static void on_live(uint32_t n, uint32_t flags)
{
    uint32_t want[2] = {0, 0};
    if (n == sizeof want) {
        read_exact(want, sizeof want);
    } else {
        drain(n);
    }
    if (g_usb_lost) return;
    if (flags & 1) {
        on_analysis([] { listen_again(); });
        want[0] = 0;
        want[1] = g_next;
    }
    uint32_t stream, windows, window, count;
    uint8_t* end = g_usb_data;
    {
        KeptLock lock;
        stream = g_stream;
        windows = g_windows;
        const uint32_t oldest = windows > kKept ? windows - kKept : 0;
        window = want[0] < oldest ? oldest : want[0] > windows ? windows : want[0];
        count = g_packed ? windows - window : 0;
        if (count > 4) count = 4;
        for (uint32_t i = window; i != window + count; i++) {
            const uint8_t* slot = g_packed + i % kKept * (4 + kPacked);
            uint32_t len;
            memcpy(&len, slot, 4);
            memcpy(end, slot, 4 + len);
            end += 4 + len;
        }
    }
    const uint32_t blocks = g_blocks;
    uint32_t block = blocks - want[1] > kRingBlocks - kHopBlocks ? blocks - (kRingBlocks - kHopBlocks) : want[1];
    uint32_t audio = (flags & 2) && g_rx ? blocks - block : 0;
    if (audio > kHopBlocks) audio = kHopBlocks;
    write_exact("RSLV", 4);
    write_u32(g_mic_failed ? 2 : g_rx ? 1 : 0);
    write_u32(stream);
    write_u32(windows);
    write_u32(window);
    write_u32(count);
    write_exact(g_usb_data, end - g_usb_data);
    write_u32(block);
    write_u32(audio);
    for (; audio; audio--, block++) {
        write_exact(g_ring + block % kRingBlocks * kBlock, kBlock * sizeof(int16_t));
    }
}

static void on_log(uint32_t done)
{
    static constexpr uint32_t kRows = 256;
    static_assert(kRows * sizeof(LogAlert) <= kUsbBytes && 4 * (4 + kPacked) <= kUsbBytes, "Copies fit the USB buffer");
    uint32_t next, count;
    {
        LogLock lock;
        log_done(kReaderPc, done);
        count = log_read(kReaderPc, (LogAlert*)g_usb_data, kRows, &next);
    }
    write_exact("RSLG", 4);
    write_u32((uint32_t)(esp_timer_get_time() / 1000000));
    write_u32(g_log.boot);
    write_u32(next);
    write_u32(count);
    write_exact(g_usb_data, count * sizeof(LogAlert));
}

static void on_test(uint32_t n)
{
    test_stop();
    bool ok = n == 0;
    if (n && n <= 4 * 1024 * 1024 && n % 8 == 0 && g_rx) {
        g_test_frames = (int32_t*)heap_caps_malloc(n, MALLOC_CAP_SPIRAM);
    }
    if (g_test_frames) {
        read_exact(g_test_frames, n);
        g_test_bytes = n;
        ok = !g_usb_lost && test_start();
        if (!ok) test_stop();
    } else {
        drain(n);
    }
    write_exact("RSTS", 4);
    write_u32(ok);
}

static void on_wifi(uint32_t n)
{
    uint32_t status = 0;
    if (n == sizeof(WifiConfig)) {
        WifiConfig config;
        read_exact(&config, sizeof config);
        if (g_usb_lost) return;
        status = !wifi_config_ok(config) ? 1 : !settings_write("wifi", &config, sizeof config) ? 3 : !wifi_use(config) ? 2 : 0;
    } else if (n) {
        drain(n);
        status = 1;
    }
    const WifiStatus now = wifi_status();
    write_exact("RSWF", 4);
    write_u32(status);
    write_exact(&now, sizeof now);
}

static void on_mqtt(uint32_t n)
{
    static_assert(sizeof(MqttConfig) <= kUsbBytes, "The settings fit the USB buffer");
    uint32_t status = 0;
    if (n == sizeof(MqttConfig)) {
        read_exact(g_usb_data, n);
        if (g_usb_lost) return;
        const MqttConfig& config = *(const MqttConfig*)g_usb_data;
        status = !mqtt_config_ok(config) ? 1 : !mqtt_save(config) ? 3 : 0;
    } else if (n) {
        drain(n);
        status = 1;
    }
    const MqttStatus now = mqtt_status();
    write_exact("RSMQ", 4);
    write_u32(status);
    write_exact(&now, sizeof now);
}

static void on_mel(uint32_t n)
{
    int16_t* win = (int16_t*)g_usb_data;
    if (n != (uint32_t)kWin) {
        drain(n * sizeof(int16_t));
        write_exact("RSIN", 4);
        write_u32(0);
        return;
    }
    read_exact(win, kWin * sizeof(int16_t));
    if (g_usb_lost) return;
    TfLiteTensor* in = g_it->input(0);
    on_analysis([&] {
        usb_takes_stream();
        rsed_mel_compute(win, kWin, g_mel);
        g_mel_valid = false;
        quantise_mel(in->data.int8);
        memcpy(g_usb_data, in->data.int8, in->bytes);
    });
    write_exact("RSIN", 4);
    write_u32((uint32_t)in->bytes);
    write_exact(g_usb_data, in->bytes);
}

static void on_model(uint32_t n)
{
    TfLiteTensor* in = g_it->input(0);
    if (n != in->bytes) {  // protocol error
        drain(n);
        write_exact("RSMO", 4);
        write_u32(0);
        return;
    }
    read_exact(g_usb_data, n);
    if (g_usb_lost) return;
    size_t len = 0;
    on_analysis([&] {
        usb_takes_stream();
        memcpy(in->data.int8, g_usb_data, n);
        g_it->Invoke();
        g_mel_valid = false;  // the input no longer belongs to the stream
        len = copy_features(g_usb_data);
    });
    write_exact("RSMO", 4);
    write_u32(len);
    write_exact(g_usb_data, len);
}

static void on_audio(uint32_t n)
{
    if (n == 0 || n > (uint32_t)kHop) {  // protocol error: report no window
        drain(n * sizeof(int16_t));
        write_exact("RSDT", 4);
        write_u32(0);
        return;
    }
    read_exact(g_usb_data, n * sizeof(int16_t));
    if (g_usb_lost) return;
    bool window = false;
    size_t len = 0;
    on_analysis([&] {
        usb_takes_stream();
        window = feed((const int16_t*)g_usb_data, n);
        len = window ? pack_window(g_usb_data) : 0;
    });
    write_exact("RSDT", 4);
    write_u32(window);
    write_exact(g_usb_data, len);
}

static const char* restart_cause(void)
{
    switch (esp_reset_reason()) {
        case ESP_RST_POWERON: return "power";
        case ESP_RST_TASK_WDT:
        case ESP_RST_INT_WDT:
        case ESP_RST_WDT: return "watchdog";
        case ESP_RST_PANIC:
        case ESP_RST_CPU_LOCKUP: return "crash";
        case ESP_RST_BROWNOUT:
        case ESP_RST_PWR_GLITCH: return "voltage";
        case ESP_RST_USB:
        case ESP_RST_JTAG: return "usb";
        case ESP_RST_SW: return "software";
        default: return "other";
    }
}

static void reply_info(void)
{
    static char text[4096];
    int len = snprintf(text, sizeof text,
                       "detector %s\nbundle_sha256 %s\nfeature_model_sha256 %s\nmodel %s\nmodel_sha256 %s\nmodel_ok %d\n",
                       kCfg->name, kCfg->bundle_sha256, kCfg->feature_model_sha256, kModels[0].name, g_model_sha,
                       (int)g_model_ok);
    for (int i = 0; i < kCfg->n_hazards; i++) {
        len += snprintf(text + len, sizeof text - len, "hazard %d %s\n", i, kCfg->hazards[i].key);
    }
    for (int s = 0; s < kCfg->n_sites; s++) {
        len += snprintf(text + len, sizeof text - len, "site %d %s\n", s, kCfg->sites[s].name);
    }
    len += snprintf(text + len, sizeof text - len, "arena %u\narena_reserved %u\n",
                    (unsigned)g_it->arena_used_bytes(), (unsigned)kArenaBytes);
    // Sample heap statistics only on INFO, outside the timed audio path. All sizes are bytes.
    for (int external = 0; external <= 1; ++external) {
        const uint32_t caps = MALLOC_CAP_8BIT | (external ? MALLOC_CAP_SPIRAM : MALLOC_CAP_INTERNAL);
        const char* pool = external ? "psram" : "internal";
        multi_heap_info_t heap;
        heap_caps_get_info(&heap, caps);
        len += snprintf(text + len, sizeof text - len,
                        "%s_total %u\n%s_free %u\n%s_min_free %u\n%s_largest %u\n",
                        pool, (unsigned)heap_caps_get_total_size(caps), pool, (unsigned)heap.total_free_bytes,
                        pool, (unsigned)heap.minimum_free_bytes, pool, (unsigned)heap.largest_free_block);
    }
#ifdef RSED_DETECT_DUAL_CORE
    len += snprintf(text + len, sizeof text - len, "inference_cores %d\n", esp_nn_dual_core_active() ? 2 : 1);
#else
    len += snprintf(text + len, sizeof text - len, "inference_cores 1\n");
#endif
    len += snprintf(text + len, sizeof text - len, "mic %s\nmic_dropped %u\nmic_overflows %u\nevents %u\nalerts_lost %u\n",
                    g_mic_failed ? "error" : !g_rx ? "none" : g_mic.source == kMicPdm ? "pdm" : "i2s",
                    (unsigned)g_dropped, (unsigned)g_overflows, (unsigned)(g_log.end - g_log.unread[kReaderPc].first),
                    (unsigned)(g_log.unread[kReaderPc].lost + g_notes_lost + g_unwritten));
    len += snprintf(text + len, sizeof text - len, "alert_log %s\n", g_log.ok ? "ok" : "error");
    len += snprintf(text + len, sizeof text - len, "restart %s\nuptime_s %u\n", restart_cause(),
                    (unsigned)(esp_timer_get_time() / 1000000));
    if (g_mic.alert_pin >= 0) {
        len += snprintf(text + len, sizeof text - len, "alert_level %d\n", gpio_get_level((gpio_num_t)g_mic.alert_pin));
    }
    static const char* const kWifi[] = {"off", "joining", "joined", "waiting", "error"};
    len += snprintf(text + len, sizeof text - len, "wifi %s\n", kWifi[g_wifi_state]);
    static const char* const kMqtt[] = {"off", "waiting", "connecting", "connected", "retrying", "error"};
    len += snprintf(text + len, sizeof text - len, "mqtt %s\n", kMqtt[g_mqtt_state]);
    write_exact("RSIF", 4);
    write_u32(len);
    write_exact(text, len);
}

static void serve_command(void)
{
    if (!wait_magic()) return;
    uint32_t cmd = read_u32(), n = read_u32(), flags = read_u32();
    if (g_usb_lost) return;
    if (cmd == kCmdInfo) {
        reply_info();
    } else if (cmd == kCmdReset) {
        on_analysis([] {
            usb_takes_stream();
            reset_stream();
        });
        write_exact("RSOK", 4);
    } else if (cmd == kCmdAudio) {
        on_audio(n);
    } else if (cmd == kCmdMel) {
        on_mel(n);
    } else if (cmd == kCmdModel) {
        on_model(n);
    } else if (cmd == kCmdConfig) {
        on_config(n, flags);
    } else if (cmd == kCmdLive) {
        on_live(n, flags);
    } else if (cmd == kCmdLog) {
        on_log(flags);
    } else if (cmd == kCmdTest) {
        on_test(n);
    } else if (cmd == kCmdWifi) {
        on_wifi(n);
    } else if (cmd == kCmdMqtt) {
        on_mqtt(n);
    }
}

static void usb_task(void*)
{
    for (;;) serve_command();
}
