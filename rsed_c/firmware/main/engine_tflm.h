// The analysis with TensorFlow Lite Micro. It keeps two seconds of audio, their spectrum and the tensors in PSRAM.
#pragma once
#include <math.h>

#ifdef RSED_DETECT_DUAL_CORE
#include "esp_nn_multicore.h"
#endif
#include "psa/crypto.h"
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

static constexpr int kFrames = 200;                // rsed_mel_frames(kWin)
static constexpr int kShift = kHop / RSED_HOP;     // 100 frames per hop
static constexpr size_t kArenaBytes = 1024 * 1024;

static const char* const kModelName = kModels[0].name;
static constexpr uint32_t kTakeBlocks = kHopBlocks;  // the analysis reads the ring in steps of this size

static tflite::MicroInterpreter* g_it;
static int16_t* g_pcm;     // the last kWin samples (PSRAM)
static int g_have;         // valid samples in g_pcm (right-aligned)
static float* g_mel;       // mel of the last window, mel-major [128][200] (PSRAM)
static bool g_mel_valid;   // g_mel belongs to the window that ended exactly one hop ago

static void engine_reset(void)
{
    g_have = 0;
    g_mel_valid = false;
}

static size_t engine_used(void) { return g_it->arena_used_bytes(); }
static size_t engine_reserved(void) { return kArenaBytes; }
static int8_t* engine_output(int k) { return g_it->output(k)->data.int8; }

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
    decide(outputs, (uint32_t)(t1 - t0), (uint32_t)(t2 - t1));
}

// Move the stream on by at most one hop. Write the `n` new samples to the result, then call analyze_new.
static int16_t* make_room(uint32_t n)
{
    memmove(g_pcm, g_pcm + n, (kWin - n) * sizeof(int16_t));  // keep the last kWin samples, right-aligned
    return g_pcm + kWin - n;
}

// Returns true when the `n` new samples complete a window.
static bool analyze_new(uint32_t n)
{
    const bool full_hop = n == (uint32_t)kHop;
    const bool was_full = g_have >= kWin;
    g_have = g_have + (int)n > kWin ? kWin : g_have + (int)n;
    if (g_have < kWin) return false;
    // A full hop after a window of the same clip -> reuse its frames; a short final chunk -> full window.
    run_window(full_hop && was_full && g_mel_valid);
    g_mel_valid = full_hop;
    return true;
}

static bool feed(const int16_t* chunk, uint32_t n)
{
    memcpy(make_room(n), chunk, n * sizeof(int16_t));
    return analyze_new(n);
}

// The next second of the microphone, from block `next`. Returns true when it completes a window.
static bool engine_take(uint32_t next)
{
    // The second can cross the end of the ring, so copy block by block.
    int16_t* fresh = make_room(kHop);
    for (uint32_t i = 0; i < kHopBlocks; i++) {
        memcpy(fresh + i * kBlock, g_ring + (next + i) % kRingBlocks * kBlock, kBlock * sizeof(int16_t));
    }
    return analyze_new(kHop);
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

static bool engine_open(void)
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
    const bool ok = g_it->AllocateTensors() == kTfLiteOk;
    g_pcm = (int16_t*)heap_caps_calloc(kWin, sizeof(int16_t), MALLOC_CAP_SPIRAM);
    g_mel = (float*)heap_caps_malloc(RSED_N_MELS * kFrames * sizeof(float), MALLOC_CAP_SPIRAM);
    return ok && g_pcm && g_mel;
}

// Every core of the chip helps from now on, if the build allows it.
static void engine_use_cores(void)
{
#ifdef RSED_DETECT_DUAL_CORE
    esp_nn_dual_core_enable();
#endif
}

static int engine_cores(void)
{
#ifdef RSED_DETECT_DUAL_CORE
    return esp_nn_dual_core_active() ? 2 : 1;
#else
    return 1;
#endif
}
