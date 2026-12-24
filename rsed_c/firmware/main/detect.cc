// rsed firmware, detect app (RSED_APP=detect): the complete detector on a continuous audio stream.
//
// Audio arrives in chunks over USB, or from a microphone on the board once the user has saved its pins. The board keeps the last 2 s; after
// every full 1 s chunk (once 2 s are buffered) it runs one window:
//   C mel front end (streaming: frames 2..98 reused from the previous window, 103 new frames) -> int8 feature
//   model (TFLite Micro + ESP-NN) -> rsed_detector (heads, scores, k-of-n, fallback, alert onset, relabelling)
//   at every site of the detector (one decision state per site).
// A shorter final chunk ends the clip with one window on its last 2 s (the benchmark's tile_starts rule).
// The detector configuration is rsed_c/core/models/<RSED_DETECTOR>.h (rsed build c-header <bundle>); the staged model
// must be the bundle's feature model: its sha256 is checked at start and reported by INFO.
//
// Binary protocol (little endian, uint32), USB-Serial-JTAG driver:
//   request "RSRQ" cmd n_samples flags [n_samples x int16 if cmd == AUDIO]
//     cmd 1 INFO   reply "RSIF" len text            (detector, bundle and model sha256, hazards, sites, arena)
//     cmd 4 RESET  reply "RSOK"                     (new clip: clears the audio buffer and the detector state)
//     cmd 5 AUDIO  reply "RSDT" n_windows [window]  (n_windows = 0 or 1)
//     cmd 6 MEL    request carries one window of int16 audio; reply "RSIN" n [n x int8 model input]
//                  (the C mel of the window, quantised; the stream's mel is then recomputed in full)
//     cmd 7 MODEL  request carries n_samples = n int8 model inputs; reply "RSMO" n_features [int8 raw features]
//                  (the feature model alone on a given input, for parity checks)
//     cmd 10 CONFIG reply "RSCF" status MicConfig   (n = 0 reads it, n = 16 applies it, flag 1 also saves it;
//                  status: 0 done, 1 invalid, 2 the driver refused it, 3 not saved)
//     cmd 11 LIVE  request carries next_window next_block; flag 1 starts a new stream, flag 2 asks for audio
//                  reply "RSLV" state stream windows first_window n [n x (length window)] first_block n_blocks [int16]
//                  (state: 0 no microphone, 1 listening, 2 the driver refused it)
//     cmd 12 EVENTS reply "RSEV" uptime_s first n [n x (time_s u32, site << 12 | sounds u16, loud sounds u16)]
//                  (alerts since power-on; flags = the first event to keep, older ones are forgotten)
//     cmd 13 TEST  n bytes of 32-bit stereo frames to loop on the microphone's data pin, 0 stops; reply "RSTS" ok
// RESET, AUDIO, MEL and MODEL pause the microphone of the board until the PC is silent for 10 s.
// The board never writes to USB without a request, so it also runs from a charger.
//   window: mel_us invoke_us detector_us n_sites
//           [n_sites x (onset fired_bits primary_bits n_hazards x float score)]
//           n_features [n_features x int8 raw features: main outputs then extra outputs]
#include <math.h>
#include <stdio.h>
#include <string.h>

#include "driver/usb_serial_jtag.h"
#include "esp_heap_caps.h"
#include "esp_log.h"
#include "esp_system.h"
#include "esp_task_wdt.h"
#ifdef RSED_DETECT_DUAL_CORE
#include "esp_nn_multicore.h"
#endif
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/task.h"
#include "psa/crypto.h"
#include "rsed_detector.h"
#include "rsed_mel.h"
#include "rsed_mel_tables.h"
#include "tensorflow/lite/micro/micro_interpreter.h"
#include "tensorflow/lite/micro/micro_mutable_op_resolver.h"
#include "tensorflow/lite/micro/schema/schema_generated.h"
#include "mic_input.h"
#include RSED_DETECTOR_HEADER

struct ModelEntry {
    const char* name;
    const uint8_t* model;
    size_t model_len;
    const uint8_t* golden_in;
    size_t golden_in_len;
    const uint8_t* golden_out;
    size_t golden_out_len;
};

#include "model_table.inc"

static constexpr int kWin = 2 * RSED_SAMPLE_RATE;  // 64000 samples
static constexpr int kHop = RSED_SAMPLE_RATE;      // 32000 samples
static constexpr int kFrames = 200;                // rsed_mel_frames(kWin)
static constexpr int kShift = kHop / RSED_HOP;     // 100 frames per hop
static constexpr size_t kArenaBytes = 1024 * 1024;

static const rsed_detector_cfg_t* const kCfg = &RSED_DETECTOR_CFG;

static tflite::MicroInterpreter* g_it;
static rsed_detector_t g_det;
static int16_t* g_pcm;     // the last kWin samples (PSRAM)
static int g_have;         // valid samples in g_pcm (right-aligned)
static int16_t g_hop[kHop];  // one hop of the microphone on its way into the stream (internal RAM)
static float* g_mel;       // mel of the last window, mel-major [128][200] (internal RAM)
static bool g_mel_valid;   // g_mel belongs to the window that ended exactly one hop ago
static char g_model_sha[65];
static bool g_model_ok;    // the staged model is the detector's feature model

#include "usb_frames.h"

static void reset_stream(void)
{
    g_have = 0;
    g_mel_valid = false;
    rsed_detector_reset(&g_det);
}

// Mel of the current 2 s window into g_mel. With reuse, only the frames that differ from the previous
// window (one hop earlier) are computed: 0 and 1 (reflect padding at the start), 99 (was the previous
// window's edge frame 199) and the new frames 100..199. Frames 2..98 equal the previous 102..198 exactly.
static void window_mel(bool reuse)
{
    if (!reuse) {
        rsed_mel_compute(g_pcm, kWin, g_mel);
        return;
    }
    for (int b = 0; b < RSED_N_MELS; b++) {
        float* row = g_mel + b * kFrames;
        memmove(row + 2, row + 2 + kShift, (kFrames - kShift - 3) * sizeof(float));  // 102..198 -> 2..98
    }
    for (int t = 0; t < kFrames; t++) {
        if (t < 2 || t >= kFrames - kShift - 1) {
            rsed_mel_frame(g_pcm, kWin, t, g_mel + t, kFrames);
        }
    }
}

static void quantise_mel(int8_t* out)
{
    TfLiteTensor* in = g_it->input(0);
    const float s = in->params.scale;
    const int zp = in->params.zero_point;
    for (int j = 0; j < RSED_N_MELS * kFrames; j++) {
        long q = lrintf(g_mel[j] / s) + zp;
        out[j] = (int8_t)(q < -128 ? -128 : q > 127 ? 127 : q);
    }
}

static uint32_t g_times[3];                         // mel, invoke, detector of the last window in us
static rsed_decision_t g_decisions[RSED_MAX_SITES];  // its decisions

static void run_window(bool reuse)
{
    int64_t t0 = esp_timer_get_time();
    window_mel(reuse);
    int64_t t1 = esp_timer_get_time();
    quantise_mel(g_it->input(0)->data.int8);
    g_it->Invoke();
    int64_t t2 = esp_timer_get_time();
    const int8_t* outputs[RSED_MAX_SEGMENTS] = {0};
    for (size_t k = 0; k < g_it->outputs_size() && k < RSED_MAX_SEGMENTS; k++) {
        outputs[k] = g_it->output(k)->data.int8;
    }
    rsed_detector_step(&g_det, outputs, g_decisions);
    int64_t t3 = esp_timer_get_time();
    g_times[0] = (uint32_t)(t1 - t0);
    g_times[1] = (uint32_t)(t2 - t1);
    g_times[2] = (uint32_t)(t3 - t2);
}

// The raw features of the last inference. Returns their number.
static size_t copy_features(uint8_t* out)
{
    uint8_t* p = out;
    for (int sg = 0; sg < kCfg->n_segments; sg++) {
        memcpy(p, g_it->output(kCfg->segments[sg].tflm_output)->data.int8, kCfg->segments[sg].length);
        p += kCfg->segments[sg].length;
    }
    return p - out;
}

// The last window in the form that the PC reads. Returns its length.
static constexpr size_t kPacked = 4 * (5 + RSED_MAX_SITES * (4 + RSED_MAX_HAZARDS)) + RSED_MAX_FEATURES;

static size_t pack_window(uint8_t* out)
{
    uint8_t* p = out;
    auto put = [&p](const void* data, size_t n) {
        memcpy(p, data, n);
        p += n;
    };
    auto put_u32 = [&put](uint32_t v) { put(&v, 4); };
    put(g_times, sizeof g_times);
    put_u32(kCfg->n_sites);
    for (int s = 0; s < kCfg->n_sites; s++) {
        const rsed_decision_t& r = g_decisions[s];
        uint32_t fired = 0, primary = 0;
        for (int i = 0; i < kCfg->n_hazards; i++) {
            fired |= (uint32_t)r.fired[i] << i;
            primary |= (uint32_t)r.primary[i] << i;
        }
        put_u32(r.onset);
        put_u32(fired);
        put_u32(primary);
        put_u32(kCfg->n_hazards);
        put(r.score, kCfg->n_hazards * sizeof(float));
    }
    put_u32(kCfg->n_main + kCfg->n_extra);
    return p + copy_features(p) - out;
}

// Add at most one hop to the stream. Returns true when this completes a window.
static bool feed(const int16_t* chunk, uint32_t n)
{
    memmove(g_pcm, g_pcm + n, (kWin - n) * sizeof(int16_t));  // keep the last kWin samples, right-aligned
    memcpy(g_pcm + kWin - n, chunk, n * sizeof(int16_t));
    const bool full_hop = n == (uint32_t)kHop;
    const bool was_full = g_have >= kWin;
    g_have = g_have + (int)n > kWin ? kWin : g_have + (int)n;
    if (g_have < kWin) return false;
    // A full hop after a window of the same clip -> reuse its frames; a short final chunk -> full window.
    run_window(full_hop && was_full && g_mel_valid);
    g_mel_valid = full_hop;
    return true;
}

// ---- listening to the board's own microphone ----

static constexpr uint32_t kHopBlocks = kHop / kBlock;
static constexpr uint32_t kRepeatBlocks = 10 * kHopBlocks;  // A pause under 10 s continues the same sound.
static constexpr uint32_t kKept = 64;                       // windows that the PC can still ask for
static constexpr uint32_t kEvents = 256;
static constexpr int64_t kUsbHoldUs = 10 * 1000000;

struct Event {
    uint32_t seconds;        // since power-on
    uint16_t sounds, loud;   // sounds: one bit per sound, and the profile in the top four bits
};

// Protects the kept windows, their counters and the alerts below. Hold it only to copy, never while waiting for USB.
static SemaphoreHandle_t g_kept_lock = xSemaphoreCreateMutex();

struct KeptLock {
    KeptLock() { xSemaphoreTake(g_kept_lock, portMAX_DELAY); }
    ~KeptLock() { xSemaphoreGive(g_kept_lock); }
};

static uint8_t* g_packed;          // kKept x (length, window), PSRAM
static uint32_t g_next;            // the next block that the detector reads
static uint32_t g_stream;          // counts streams, so that the PC notices a restart
static uint32_t g_windows;         // windows of this stream
static uint32_t g_dropped;         // hops that came too fast for the detector
static bool g_usb_audio;           // true: the stream is audio from the PC, false: from the microphone
static int64_t g_usb_until;        // the microphone waits until this time (us) after the last audio from the PC
static int64_t g_alert_until;      // when the alert pin goes off (us), 0 while it is off
static Event g_events[kEvents];
static uint32_t g_event_first, g_event_next;

static void listen_again(void)
{
    reset_stream();
    g_usb_audio = false;
    KeptLock lock;
    g_next = g_blocks;
    g_windows = 0;
    g_stream++;
}

static void usb_takes_stream(void)
{
    if (!g_usb_audio) reset_stream();
    g_usb_audio = true;
    g_usb_until = esp_timer_get_time() + kUsbHoldUs;
}

static void alert_pin(bool on)
{
    if (g_mic.alert_pin >= 0) gpio_set_level((gpio_num_t)g_mic.alert_pin, on != (bool)g_mic.alert_low);
}

static void note_window(void)
{
    static uint32_t last[RSED_MAX_HAZARDS];
    static bool heard[RSED_MAX_HAZARDS];
    const int site = g_mic.site < kCfg->n_sites ? g_mic.site : 0;
    const rsed_decision_t& r = g_decisions[site];
    uint16_t started = 0, loud = 0;
    for (int i = 0; i < kCfg->n_hazards; i++) {
        if (!r.fired[i]) continue;
        if (!heard[i] || g_next - last[i] >= kRepeatBlocks) started |= 1u << i;
        if (!(g_mic.muted >> i & 1)) loud |= 1u << i;
        heard[i] = true;
        last[i] = g_next;
    }
    const int64_t now = esp_timer_get_time();
    if (loud) {
        alert_pin(true);
        g_alert_until = now + g_mic.hold_s * 1000000LL;
    }
    if (started) {
        KeptLock lock;
        g_events[g_event_next++ % kEvents] = {(uint32_t)(now / 1000000), (uint16_t)(started | site << 12),
                                              (uint16_t)(started & loud)};
        if (g_event_next - g_event_first > kEvents) g_event_first = g_event_next - kEvents;
    }
}

static void listen_step(void)
{
    if (g_alert_until && esp_timer_get_time() >= g_alert_until) {
        alert_pin(false);
        g_alert_until = 0;
    }
    if (!g_rx || !g_packed || (g_usb_audio && esp_timer_get_time() < g_usb_until)) return;
    if (g_usb_audio) listen_again();
    const uint32_t ready = g_blocks - g_next;
    if (ready > kRingBlocks - kHopBlocks) {  // The oldest audio is being overwritten.
        g_dropped += ready / kHopBlocks;
        listen_again();
        return;
    }
    if (ready < kHopBlocks) return;
    for (uint32_t i = 0; i < kHopBlocks; i++) {
        memcpy(g_hop + i * kBlock, g_ring + (g_next + i) % kRingBlocks * kBlock, kBlock * sizeof(int16_t));
    }
    g_next += kHopBlocks;
    if (!feed(g_hop, kHop)) return;
    {
        KeptLock lock;
        uint8_t* slot = g_packed + g_windows++ % kKept * (4 + kPacked);
        const uint32_t len = pack_window(slot + 4);
        memcpy(slot, &len, 4);
    }
    note_window();
}

static bool apply_config(const MicConfig& config)
{
    test_stop();
    const bool ok = mic_start(config);
    g_alert_until = 0;
    listen_again();
    return ok;
}

// ---- work of the USB task on the analysis ----

// Only the analysis task, which is app_main, touches the model, the stream and the microphone settings.
struct Job {
    void (*run)(void* work);
    void* work;
    TaskHandle_t from;
};
static QueueHandle_t g_jobs = xQueueCreate(1, sizeof(Job));

// Run `work` in the analysis task and wait for its end. Call this only from the USB task.
template <typename Work>
static void on_analysis(Work&& work)
{
    const Job job = {[](void* w) { (*(Work*)w)(); }, (void*)&work, xTaskGetCurrentTaskHandle()};
    xQueueSend(g_jobs, &job, portMAX_DELAY);
    ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
}

static void run_jobs(TickType_t wait)
{
    Job job;
    if (xQueueReceive(g_jobs, &job, wait) != pdTRUE) return;
    job.run(job.work);
    xTaskNotifyGive(job.from);
}

#include "usb_commands.h"

static void model_sha256(void)
{
    unsigned char h[32];
    size_t n = 0;
    if (psa_crypto_init() != PSA_SUCCESS ||
        psa_hash_compute(PSA_ALG_SHA_256, kModels[0].model, kModels[0].model_len, h, sizeof h, &n) != PSA_SUCCESS) {
        g_model_ok = false;
        return;
    }
    for (int i = 0; i < 32; i++) {
        snprintf(g_model_sha + 2 * i, 3, "%02x", h[i]);
    }
    g_model_ok = strcmp(g_model_sha, kCfg->feature_model_sha256) == 0;
}

// Restart the board when a watched task makes no progress for this long. The slowest window takes 0.4 s.
static constexpr uint32_t kWatchdogMs = 10000;

static void watchdog_start(void)
{
    esp_task_wdt_config_t config = {};
    config.timeout_ms = kWatchdogMs;
    config.trigger_panic = true;  // The default only prints a warning.
    ESP_ERROR_CHECK(esp_task_wdt_init(&config));
    ESP_ERROR_CHECK(esp_task_wdt_add(nullptr));  // The analysis. The capture task adds itself.
}

extern "C" void app_main(void)
{
    watchdog_start();
    rsed_mel_init();
    model_sha256();
    static tflite::MicroMutableOpResolver<12> resolver;
    resolver.AddAdd();
    resolver.AddConv2D();
    resolver.AddDepthwiseConv2D();
    resolver.AddHardSwish();
    resolver.AddLogistic();
    resolver.AddMean();
    resolver.AddMul();
    resolver.AddPad();
    resolver.AddReshape();
    uint8_t* arena = (uint8_t*)heap_caps_aligned_alloc(16, kArenaBytes, MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
    g_it = new tflite::MicroInterpreter(tflite::GetModel(kModels[0].model), resolver, arena, kArenaBytes);
    bool ok = g_it->AllocateTensors() == kTfLiteOk;
    g_pcm = (int16_t*)heap_caps_calloc(kWin, sizeof(int16_t), MALLOC_CAP_SPIRAM);
    g_usb_data = (uint8_t*)heap_caps_malloc(kUsbBytes, MALLOC_CAP_SPIRAM);
    g_mel = (float*)heap_caps_malloc(RSED_N_MELS * kFrames * sizeof(float), MALLOC_CAP_INTERNAL);
    rsed_detector_init(&g_det, kCfg);
    reset_stream();
    printf("rsed detect: %s with %s (%s), %s; switching the USB console to binary mode\n", kCfg->name,
           kModels[0].name, g_model_ok ? "its feature model" : "NOT ITS FEATURE MODEL",
           ok && g_pcm && g_mel && g_usb_data ? "ready" : "FAILED");
    vTaskDelay(pdMS_TO_TICKS(100));
    esp_log_level_set("*", ESP_LOG_NONE);
    usb_serial_jtag_driver_config_t cfg = USB_SERIAL_JTAG_DRIVER_CONFIG_DEFAULT();
    cfg.rx_buffer_size = 16384;
    cfg.tx_buffer_size = 16384;
    usb_serial_jtag_driver_install(&cfg);
    g_usb_wait = pdMS_TO_TICKS(2000);
#ifdef RSED_DETECT_DUAL_CORE
    if (ok && g_pcm && g_mel && g_usb_data) esp_nn_dual_core_enable();
#endif
    g_packed = (uint8_t*)heap_caps_malloc(kKept * (4 + kPacked), MALLOC_CAP_SPIRAM);
    MicConfig saved;
    if (ok && g_pcm && g_mel && g_usb_data && config_load(&saved)) apply_config(saved);
    // The analysis stays on core 0. Without a request, the USB task sleeps.
    ESP_ERROR_CHECK(xTaskCreatePinnedToCore(usb_task, "usb", 4096, nullptr, 2, nullptr, 1) == pdPASS ? ESP_OK : ESP_ERR_NO_MEM);
    for (;;) {
        esp_task_wdt_reset();
        if (ok && g_pcm && g_mel && g_usb_data) listen_step();
        run_jobs(1);
    }
}
