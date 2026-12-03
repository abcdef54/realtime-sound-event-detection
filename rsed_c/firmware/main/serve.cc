// rsed firmware, serve app (RSED_APP=serve): the step-2 "same answers" check.
//
// The host (rsed_c/host/parity.py) sends 16-bit audio windows over the USB serial port. For each
// window the board runs the C mel front end (rsed_c/core/rsed_mel.c), quantises the mel image
// for every staged model, runs the models with TFLite Micro + ESP-NN, and returns the float mel
// image, the raw output tensors and the timings.
//
// Binary protocol (little endian, all integers uint32), on the USB-Serial-JTAG driver:
//   request  "RSRQ" cmd n_samples flags [n_samples x int16 audio if cmd == RUN]
//   INFO (cmd 1) reply  "RSIF" text_len text
//            text: one line per model "model <i> <name> <input_type> <scale> <zp> <arena_bytes>"
//                  and per output     "out <i> <k> <bytes> <type> <scale> <zp>"
//   MELPROF (cmd 3, n_samples of the last RUN window) reply "RSMP" total_us then 5 x uint64 cycles per mel stage
//   RUN  (cmd 2) reply  "RSRS" status n_models mel_us n_mel_floats [n_mel_floats x float32]
//                       then per model: invoke_us out_bytes [out_bytes raw output tensors, in order]

#include <inttypes.h>
#include <math.h>
#include <stdio.h>
#include <string.h>

#include "driver/usb_serial_jtag.h"
#include "esp_cpu.h"
#include "esp_heap_caps.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "rsed_mel.h"
#include "rsed_mel_tables.h"
#include "tensorflow/lite/micro/micro_interpreter.h"
#include "tensorflow/lite/micro/micro_mutable_op_resolver.h"
#include "tensorflow/lite/micro/schema/schema_generated.h"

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

static constexpr uint32_t kCmdInfo = 1, kCmdRun = 2, kCmdMelProfile = 3;
static constexpr int kMaxSamples = 2 * RSED_SAMPLE_RATE;  // the mel buffer for this fits in internal RAM
static constexpr size_t kArenaBytes = 1024 * 1024;
static constexpr int kMaxModels = 4;

struct Slot {
    const ModelEntry* entry;
    tflite::MicroInterpreter* it;
};

static Slot g_slots[kMaxModels];
static int g_n_slots = 0;

using Resolver = tflite::MicroMutableOpResolver<12>;
static Resolver g_resolver;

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

// Slide over incoming bytes until "RSRQ" (resynchronises after any garbage).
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

static const char* type_name(TfLiteType t)
{
    return t == kTfLiteInt8 ? "int8" : t == kTfLiteFloat32 ? "float32" : "other";
}

static void setup_models(void)
{
    g_resolver.AddAdd();
    g_resolver.AddConv2D();
    g_resolver.AddDepthwiseConv2D();
    g_resolver.AddHardSwish();
    g_resolver.AddLogistic();
    g_resolver.AddMean();
    g_resolver.AddMul();
    g_resolver.AddPad();
    g_resolver.AddReshape();
    g_resolver.AddQuantize();
    g_resolver.AddDequantize();
    const int n = (int)(sizeof kModels / sizeof kModels[0]);
    for (int i = 0; i < n && g_n_slots < kMaxModels; i++) {
        uint8_t* arena = (uint8_t*)heap_caps_aligned_alloc(16, kArenaBytes, MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
        auto* it = new tflite::MicroInterpreter(tflite::GetModel(kModels[i].model), g_resolver, arena, kArenaBytes);
        if (!arena || it->AllocateTensors() != kTfLiteOk) {
            printf("rsed serve: model %s failed to load\n", kModels[i].name);
            continue;
        }
        g_slots[g_n_slots++] = {&kModels[i], it};
    }
}

static void reply_info(void)
{
    static char text[2048];
    int len = 0;
    for (int i = 0; i < g_n_slots; i++) {
        tflite::MicroInterpreter* it = g_slots[i].it;
        TfLiteTensor* in = it->input(0);
        len += snprintf(text + len, sizeof text - len, "model %d %s %s %.9g %d %u\n", i, g_slots[i].entry->name,
                        type_name(in->type), (double)in->params.scale, (int)in->params.zero_point,
                        (unsigned)it->arena_used_bytes());
        for (size_t k = 0; k < it->outputs_size(); k++) {
            TfLiteTensor* o = it->output(k);
            len += snprintf(text + len, sizeof text - len, "out %d %u %u %s %.9g %d\n", i, (unsigned)k,
                            (unsigned)o->bytes, type_name(o->type), (double)o->params.scale,
                            (int)o->params.zero_point);
        }
    }
    write_exact("RSIF", 4);
    write_u32(len);
    write_exact(text, len);
}

static void run_window(int16_t* pcm, float* mel, uint32_t n_samples)
{
    read_exact(pcm, n_samples * sizeof(int16_t));
    const int frames = rsed_mel_frames(n_samples);
    const uint32_t n_mel = RSED_N_MELS * frames;
    int64_t t0 = esp_timer_get_time();
    rsed_mel_compute(pcm, n_samples, mel);
    uint32_t mel_us = (uint32_t)(esp_timer_get_time() - t0);

    write_exact("RSRS", 4);
    write_u32(0);
    write_u32(g_n_slots);
    write_u32(mel_us);
    write_u32(n_mel);
    write_exact(mel, n_mel * sizeof(float));
    for (int i = 0; i < g_n_slots; i++) {
        tflite::MicroInterpreter* it = g_slots[i].it;
        TfLiteTensor* in = it->input(0);
        uint32_t invoke_us = 0, out_bytes = 0;
        bool ok = in->bytes == n_mel * (in->type == kTfLiteInt8 ? 1 : 4);
        if (ok) {
            if (in->type == kTfLiteInt8) {
                const float s = in->params.scale;
                const int zp = in->params.zero_point;
                for (uint32_t j = 0; j < n_mel; j++) {
                    long q = lrintf(mel[j] / s) + zp;  // round half to even, like np.round
                    in->data.int8[j] = (int8_t)(q < -128 ? -128 : q > 127 ? 127 : q);
                }
            } else {
                memcpy(in->data.f, mel, n_mel * sizeof(float));
            }
            int64_t t1 = esp_timer_get_time();
            ok = it->Invoke() == kTfLiteOk;
            invoke_us = (uint32_t)(esp_timer_get_time() - t1);
        }
        for (size_t k = 0; ok && k < it->outputs_size(); k++) {
            out_bytes += it->output(k)->bytes;
        }
        write_u32(invoke_us);
        write_u32(ok ? out_bytes : 0);
        for (size_t k = 0; ok && k < it->outputs_size(); k++) {
            write_exact(it->output(k)->data.raw, it->output(k)->bytes);
        }
    }
}

static uint32_t cycles(void)
{
    return esp_cpu_get_cycle_count();
}

// Time the mel stages on the last window (the audio is still in pcm).
static void mel_profile(const int16_t* pcm, float* mel, uint32_t n_samples)
{
    static uint64_t prof[5];
    memset(prof, 0, sizeof prof);
    rsed_mel_set_profiler(cycles, prof);
    int64_t t0 = esp_timer_get_time();
    rsed_mel_compute(pcm, n_samples, mel);
    uint32_t total_us = (uint32_t)(esp_timer_get_time() - t0);
    rsed_mel_set_profiler(nullptr, nullptr);
    write_exact("RSMP", 4);
    write_u32(total_us);
    write_exact(prof, sizeof prof);
}

extern "C" void app_main(void)
{
    rsed_mel_init();
    setup_models();
    int16_t* pcm = (int16_t*)heap_caps_malloc(kMaxSamples * sizeof(int16_t), MALLOC_CAP_SPIRAM);
    // internal RAM: the mel-major writes (stride = n_frames) would miss the cache on every write in PSRAM
    float* mel = (float*)heap_caps_malloc(RSED_N_MELS * rsed_mel_frames(kMaxSamples) * sizeof(float), MALLOC_CAP_INTERNAL);
    printf("rsed serve: %d model(s) ready, switching the USB console to binary mode\n", g_n_slots);
    vTaskDelay(pdMS_TO_TICKS(100));
    esp_log_level_set("*", ESP_LOG_NONE);  // nothing else may write to the port from here on
    usb_serial_jtag_driver_config_t cfg = USB_SERIAL_JTAG_DRIVER_CONFIG_DEFAULT();
    cfg.rx_buffer_size = 16384;
    cfg.tx_buffer_size = 16384;
    usb_serial_jtag_driver_install(&cfg);

    for (;;) {
        wait_magic();
        uint32_t cmd = read_u32(), n_samples = read_u32();
        read_u32();  // flags (unused)
        if (cmd == kCmdInfo) {
            reply_info();
        } else if (cmd == kCmdMelProfile && n_samples >= 2 && n_samples <= (uint32_t)kMaxSamples && pcm && mel) {
            mel_profile(pcm, mel, n_samples);
        } else if (cmd == kCmdRun && n_samples >= 2 && n_samples <= (uint32_t)kMaxSamples && pcm && mel) {
            run_window(pcm, mel, n_samples);
        } else {
            write_exact("RSRS", 4);
            write_u32(1);  // bad request
        }
    }
}
