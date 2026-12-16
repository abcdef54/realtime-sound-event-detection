// rsed firmware, detect app (RSED_APP=detect): the complete detector on a continuous audio stream.
//
// Audio arrives in chunks over USB (the stand-in for a microphone). The board keeps the last 2 s; after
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
//   window: mel_us invoke_us detector_us n_sites
//           [n_sites x (onset fired_bits primary_bits n_hazards x float score)]
//           n_features [n_features x int8 raw features: main outputs then extra outputs]
#include <math.h>
#include <stdio.h>
#include <string.h>

#include "driver/usb_serial_jtag.h"
#include "esp_heap_caps.h"
#include "esp_log.h"
#ifdef RSED_DETECT_DUAL_CORE
#include "esp_nn_multicore.h"
#endif
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "psa/crypto.h"
#include "rsed_detector.h"
#include "rsed_mel.h"
#include "rsed_mel_tables.h"
#include "tensorflow/lite/micro/micro_interpreter.h"
#include "tensorflow/lite/micro/micro_mutable_op_resolver.h"
#include "tensorflow/lite/micro/schema/schema_generated.h"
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

static constexpr uint32_t kCmdInfo = 1, kCmdReset = 4, kCmdAudio = 5, kCmdMel = 6, kCmdModel = 7;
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
static float* g_mel;       // mel of the last window, mel-major [128][200] (internal RAM)
static bool g_mel_valid;   // g_mel belongs to the window that ended exactly one hop ago
static char g_model_sha[65];
static bool g_model_ok;    // the staged model is the detector's feature model

static void read_exact(void* buf, size_t n)
{
    uint8_t* p = (uint8_t*)buf;
    while (n) {
        int r = usb_serial_jtag_read_bytes(p, n > 4096 ? 4096 : n, portMAX_DELAY);
        if (r > 0) {
            p += r;
            n -= r;
        }
    }
}

static void write_exact(const void* buf, size_t n)
{
    const uint8_t* p = (const uint8_t*)buf;
    while (n) {
        int w = usb_serial_jtag_write_bytes(p, n > 4096 ? 4096 : n, portMAX_DELAY);
        if (w > 0) {
            p += w;
            n -= w;
        }
    }
}

static void write_u32(uint32_t v)
{
    write_exact(&v, 4);
}

static uint32_t read_u32(void)
{
    uint32_t v;
    read_exact(&v, 4);
    return v;
}

static void wait_magic(void)
{
    const char* m = "RSRQ";
    int got = 0;
    while (got < 4) {
        uint8_t c;
        read_exact(&c, 1);
        got = (c == (uint8_t)m[got]) ? got + 1 : (c == (uint8_t)m[0] ? 1 : 0);
    }
}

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
    static rsed_decision_t r[RSED_MAX_SITES];
    rsed_detector_step(&g_det, outputs, r);
    int64_t t3 = esp_timer_get_time();

    write_u32(1);
    write_u32((uint32_t)(t1 - t0));
    write_u32((uint32_t)(t2 - t1));
    write_u32((uint32_t)(t3 - t2));
    write_u32(kCfg->n_sites);
    for (int s = 0; s < kCfg->n_sites; s++) {
        uint32_t fired = 0, primary = 0;
        for (int i = 0; i < kCfg->n_hazards; i++) {
            fired |= (uint32_t)r[s].fired[i] << i;
            primary |= (uint32_t)r[s].primary[i] << i;
        }
        write_u32(r[s].onset);
        write_u32(fired);
        write_u32(primary);
        write_u32(kCfg->n_hazards);
        write_exact(r[s].score, kCfg->n_hazards * sizeof(float));
    }
    write_u32(kCfg->n_main + kCfg->n_extra);
    for (int sg = 0; sg < kCfg->n_segments; sg++) {
        write_exact(outputs[kCfg->segments[sg].tflm_output], kCfg->segments[sg].length);
    }
}

static void write_features(void)
{
    write_u32(kCfg->n_main + kCfg->n_extra);
    for (int sg = 0; sg < kCfg->n_segments; sg++) {
        write_exact(g_it->output(kCfg->segments[sg].tflm_output)->data.int8, kCfg->segments[sg].length);
    }
}

static void on_mel(uint32_t n)
{
    static int16_t* win = (int16_t*)heap_caps_malloc(kWin * sizeof(int16_t), MALLOC_CAP_SPIRAM);  // first use
    if (n != (uint32_t)kWin || !win) {
        static int16_t sink[512];
        for (uint32_t i = 0; i < n; i += 512) {
            read_exact(sink, (n - i > 512 ? 512 : n - i) * sizeof(int16_t));
        }
        write_exact("RSIN", 4);
        write_u32(0);
        return;
    }
    read_exact(win, kWin * sizeof(int16_t));
    rsed_mel_compute(win, kWin, g_mel);
    g_mel_valid = false;
    TfLiteTensor* in = g_it->input(0);
    quantise_mel(in->data.int8);
    write_exact("RSIN", 4);
    write_u32((uint32_t)in->bytes);
    write_exact(in->data.int8, in->bytes);
}

static void on_model(uint32_t n)
{
    TfLiteTensor* in = g_it->input(0);
    if (n != in->bytes) {  // protocol error: drain
        static int8_t sink[1024];
        for (uint32_t i = 0; i < n; i += sizeof sink) {
            read_exact(sink, n - i > sizeof sink ? sizeof sink : n - i);
        }
        write_exact("RSMO", 4);
        write_u32(0);
        return;
    }
    read_exact(in->data.int8, n);
    g_it->Invoke();
    g_mel_valid = false;  // the input no longer belongs to the stream
    write_exact("RSMO", 4);
    write_features();
}

static void on_audio(uint32_t n)
{
    static int16_t chunk[kHop];
    if (n == 0 || n > (uint32_t)kHop) {  // protocol error: drain and report no window
        for (uint32_t i = 0; i < n; i += kHop) {
            read_exact(chunk, (n - i > (uint32_t)kHop ? kHop : n - i) * sizeof(int16_t));
        }
        write_exact("RSDT", 4);
        write_u32(0);
        return;
    }
    read_exact(chunk, n * sizeof(int16_t));
    memmove(g_pcm, g_pcm + n, (kWin - n) * sizeof(int16_t));  // keep the last kWin samples, right-aligned
    memcpy(g_pcm + kWin - n, chunk, n * sizeof(int16_t));
    const bool full_hop = n == (uint32_t)kHop;
    const bool was_full = g_have >= kWin;
    g_have = g_have + (int)n > kWin ? kWin : g_have + (int)n;
    write_exact("RSDT", 4);
    if (g_have < kWin) {
        write_u32(0);
        return;
    }
    // A full hop after a window of the same clip -> reuse its frames; a short final chunk -> full window.
    run_window(full_hop && was_full && g_mel_valid);
    g_mel_valid = full_hop;
}

static void reply_info(void)
{
    static char text[2048];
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
    write_exact("RSIF", 4);
    write_u32(len);
    write_exact(text, len);
}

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

extern "C" void app_main(void)
{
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
    g_mel = (float*)heap_caps_malloc(RSED_N_MELS * kFrames * sizeof(float), MALLOC_CAP_INTERNAL);
    rsed_detector_init(&g_det, kCfg);
    reset_stream();
    printf("rsed detect: %s with %s (%s), %s; switching the USB console to binary mode\n", kCfg->name,
           kModels[0].name, g_model_ok ? "its feature model" : "NOT ITS FEATURE MODEL",
           ok && g_pcm && g_mel ? "ready" : "FAILED");
    vTaskDelay(pdMS_TO_TICKS(100));
    esp_log_level_set("*", ESP_LOG_NONE);
    usb_serial_jtag_driver_config_t cfg = USB_SERIAL_JTAG_DRIVER_CONFIG_DEFAULT();
    cfg.rx_buffer_size = 16384;
    cfg.tx_buffer_size = 16384;
    usb_serial_jtag_driver_install(&cfg);
#ifdef RSED_DETECT_DUAL_CORE
    if (ok && g_pcm && g_mel) esp_nn_dual_core_enable();
#endif
    for (;;) {
        wait_magic();
        uint32_t cmd = read_u32(), n = read_u32();
        read_u32();  // flags
        if (cmd == kCmdInfo) {
            reply_info();
        } else if (cmd == kCmdReset) {
            reset_stream();
            write_exact("RSOK", 4);
        } else if (cmd == kCmdAudio) {
            on_audio(n);
        } else if (cmd == kCmdMel) {
            on_mel(n);
        } else if (cmd == kCmdModel) {
            on_model(n);
        }
    }
}
