// rsed firmware, bench app (RSED_APP=bench, default): step 1 speed benchmark: run each embedded TFLite model on the ESP32-S3 with
// TFLite Micro (ESP-NN kernels for int8), check its outputs against the PC's TFLite Micro
// reference outputs for the same golden input, and time Invoke():
//   * tensor arena in PSRAM, then in internal RAM when it fits;
//   * int8 models also with ESP-NN's dual-core kernel splitting;
//   * one profiled run per model: time per op type and the slowest layers.
// The whole benchmark repeats forever so the host can always capture one complete block
// (rsed_c/host/collect_bench.py). Models are staged by rsed_c/host/stage_models.py.
//
// Output lines (space separated, parsed by the host):
//   RESULT <model> <arena:psram|internal> <cores> <arena_kb> <first_ms> <median_ms> <min_ms> <max_ms> <runs> <check> <p95_ms>
//   SKIP   <model> <arena> <cores> <reason...>
//   OPTYPE <model> <op> <count> <total_ms>
//   LAYER  <model> <index> <op> <ms>

#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include <algorithm>
#include <cmath>

#include "esp_chip_info.h"
#include "esp_cpu.h"
#include "esp_flash.h"
#include "esp_heap_caps.h"
#include "esp_idf_version.h"
#include "esp_nn_multicore.h"
#include "esp_psram.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "sdkconfig.h"
#if defined(RSED_STEM_BENCH) || defined(RSED_POINTWISE_BENCH)
#include "conv_check.h"
#endif
#include "tensorflow/lite/micro/micro_interpreter.h"
#include "tensorflow/lite/micro/micro_mutable_op_resolver.h"
#include "tensorflow/lite/micro/micro_profiler_interface.h"
#include "tensorflow/lite/micro/schema/schema_generated.h"
#ifdef RSED_BENCH_FRAME_MN06
#include "rsed_mel.h"
#endif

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

static constexpr int kRunsInt8 = 20;
static constexpr int kRunsFloat = 3;
static constexpr size_t kPsramArena = 6 * 1024 * 1024;
static constexpr size_t kArenaMargin = 2 * 1024;

#ifdef RSED_BENCH_FRAME_MN06
extern const int16_t fixture_pcm[] asm("_binary_frame_mn06_pcm_bin_start");
static constexpr int pcm_samples = 32000;
static constexpr int mel_values = 128 * 200;
static constexpr int tokens = 50;
static constexpr int classes = 447;
static float* audio_mel;
static volatile int logits_passing_threshold;

static void prepare_audio(TfLiteTensor* input)
{
    rsed_mel_compute(fixture_pcm, pcm_samples, audio_mel);
    const float inverse = 1.0f / input->params.scale;
    for (int j = 0; j < mel_values; ++j) {
        const int q = static_cast<int>(nearbyintf(audio_mel[j] * inverse)) + input->params.zero_point;
        input->data.int8[j] = static_cast<int8_t>(std::clamp(q, -128, 127));
    }
}

static void aggregate_frame_logits(const TfLiteTensor* output)
{
    int8_t maxima[classes];
    memset(maxima, -128, sizeof maxima);
    for (int t = 0; t < tokens; ++t) {
        const int8_t* logits = output->data.int8 + t * classes;
        for (int c = 0; c < classes; ++c) maxima[c] = std::max(maxima[c], logits[c]);
    }
    int active = 0;
    for (int c = 0; c < classes; ++c) active += maxima[c] >= output->params.zero_point;
    logits_passing_threshold = active;
}
#endif

// ---------------------------------------------------------------------------------------------
// Profiler: records the cycle count of every op of one Invoke() while enabled.
class OpProfiler : public tflite::MicroProfilerInterface {
public:
    static constexpr int kMax = 1500;
    bool enabled = false;
    int n = 0;
    const char* tag[kMax];
    uint32_t start[kMax];
    uint32_t cycles[kMax];

    uint32_t BeginEvent(const char* t) override
    {
        if (!enabled || n >= kMax) {
            return kMax;
        }
        tag[n] = t;
        start[n] = esp_cpu_get_cycle_count();
        return n++;
    }
    void EndEvent(uint32_t h) override
    {
        if (h < (uint32_t)kMax) {
            cycles[h] = esp_cpu_get_cycle_count() - start[h];
        }
    }
};

static OpProfiler g_profiler;

using Resolver = tflite::MicroMutableOpResolver<24>;

static Resolver& resolver()
{
    static Resolver r;
    static bool ready = false;
    if (!ready) {
        r.AddAdd();
        r.AddAveragePool2D();
        r.AddConcatenation();
        r.AddConv2D();
        r.AddDepthwiseConv2D();
        r.AddDequantize();
        r.AddFullyConnected();
        r.AddHardSwish();
        r.AddLogistic();
        r.AddMean();
        r.AddMinimum();
        r.AddMaximum();
        r.AddMul();
        r.AddPad();
        r.AddQuantize();
        r.AddRelu();
        r.AddRelu6();
        r.AddReshape();
        r.AddSoftmax();
        r.AddStridedSlice();
        r.AddSub();
        ready = true;
    }
    return r;
}

static double cycles_to_ms(uint64_t c)
{
    return c / (CONFIG_ESP_DEFAULT_CPU_FREQ_MHZ * 1000.0);
}

static void print_board(void)
{
    esp_chip_info_t chip;
    esp_chip_info(&chip);
    uint32_t flash_bytes = 0;
    esp_flash_get_size(NULL, &flash_bytes);
    printf("BOARD idf=%s chip=ESP32-S3 rev=v%d.%d cores=%d cpu_mhz=%d flash_mb=%" PRIu32
           " psram_mb=%u dcache_kb=%d internal_free_kb=%u internal_largest_kb=%u\n",
           esp_get_idf_version(), chip.revision / 100, chip.revision % 100, chip.cores,
           CONFIG_ESP_DEFAULT_CPU_FREQ_MHZ, flash_bytes / (1024 * 1024),
           (unsigned)(esp_psram_get_size() / (1024 * 1024)), CONFIG_ESP32S3_DATA_CACHE_SIZE / 1024,
           (unsigned)(heap_caps_get_free_size(MALLOC_CAP_INTERNAL) / 1024),
           (unsigned)(heap_caps_get_largest_free_block(MALLOC_CAP_INTERNAL) / 1024));
}

// Compare every output tensor with the golden bytes.
static bool check_outputs(tflite::MicroInterpreter& it, const ModelEntry& m, char* out, size_t n)
{
    size_t off = 0;
    int worst_lsb = 0;
    float worst_abs = 0.f;
    bool is_float = false;
    for (size_t k = 0; k < it.outputs_size(); k++) {
        TfLiteTensor* t = it.output(k);
        if (off + t->bytes > m.golden_out_len) {
            snprintf(out, n, "golden_too_short");
            return false;
        }
        const uint8_t* g = m.golden_out + off;
        if (t->type == kTfLiteInt8) {
            for (size_t i = 0; i < t->bytes; i++) {
                worst_lsb = std::max(worst_lsb, abs((int)t->data.int8[i] - (int)((const int8_t*)g)[i]));
            }
        } else if (t->type == kTfLiteFloat32) {
            is_float = true;
            const float* gf = (const float*)g;
            for (size_t i = 0; i < t->bytes / 4; i++) {
                worst_abs = std::max(worst_abs, fabsf(t->data.f[i] - gf[i]));
            }
        }
        off += t->bytes;
    }
    if (off != m.golden_out_len) {
        snprintf(out, n, "golden_size_mismatch");
        return false;
    }
    if (is_float) {
        snprintf(out, n, "maxabs=%.2e", (double)worst_abs);
    } else {
        snprintf(out, n, "maxlsb=%d", worst_lsb);
    }
    return true;
}

static void print_profile(const char* name)
{
    struct Agg {
        const char* op;
        int count;
        uint64_t cycles;
    };
    Agg agg[24];
    int n_agg = 0;
    for (int i = 0; i < g_profiler.n; i++) {
        int a = 0;
        while (a < n_agg && strcmp(agg[a].op, g_profiler.tag[i]) != 0) {
            a++;
        }
        if (a == n_agg) {
            if (n_agg == 24) {
                continue;
            }
            agg[n_agg++] = {g_profiler.tag[i], 0, 0};
        }
        agg[a].count++;
        agg[a].cycles += g_profiler.cycles[i];
    }
    std::sort(agg, agg + n_agg, [](const Agg& x, const Agg& y) { return x.cycles > y.cycles; });
    for (int a = 0; a < n_agg; a++) {
        printf("OPTYPE %s %s %d %.2f\n", name, agg[a].op, agg[a].count, cycles_to_ms(agg[a].cycles));
    }
    int idx[OpProfiler::kMax];
    for (int i = 0; i < g_profiler.n; i++) {
        idx[i] = i;
    }
    std::sort(idx, idx + g_profiler.n, [](int x, int y) { return g_profiler.cycles[x] > g_profiler.cycles[y]; });
    for (int k = 0; k < std::min(g_profiler.n, 8); k++) {
        int i = idx[k];
        printf("LAYER %s %d %s %.2f\n", name, i, g_profiler.tag[i], cycles_to_ms(g_profiler.cycles[i]));
    }
}

#if defined(RSED_STEM_BENCH) || defined(RSED_POINTWISE_BENCH)
// Compare the changed layer and every final output outside the timed section.
static void check_conv(tflite::MicroInterpreter& it, const ModelEntry& m, conv_layer tested)
{
    const bool stem = tested == RSED_CONV_STEM;
    const int layer_bytes = stem ? RSED_STEM_OUTPUT_BYTES : RSED_POINTWISE_OUTPUT_BYTES;
    size_t bytes = 0;
    for (size_t k = 0; k < it.outputs_size(); ++k) bytes += it.output(k)->bytes;
    auto* saved = static_cast<uint8_t*>(heap_caps_malloc(bytes, MALLOC_CAP_SPIRAM));
    auto* layer = static_cast<int8_t*>(heap_caps_aligned_alloc(16, layer_bytes, MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT));
    int checked = 0;
    bool ok = saved && layer;
    bool applicable = true;
    constexpr int probes = 8;
    for (int probe = 0; probe < probes && ok; ++probe) {
        for (int pass = 0; pass < 2 && ok; ++pass) {
            int8_t* input = it.input(0)->data.int8;
            if (probe == 0) {
                memcpy(input, m.golden_in, m.golden_in_len);
            } else if (probe <= 3) {
                const int values[] = {-128, 0, 127};
                memset(input, values[probe - 1], m.golden_in_len);
            } else {
                uint32_t state = probe;
                for (size_t j = 0; j < m.golden_in_len; ++j) {
                    state = state * 1664525u + 1013904223u;
                    input[j] = (int8_t)(state >> 24);
                }
            }
            rsed_conv_check_mode(tested, pass ? RSED_CONV_COMPARE : RSED_CONV_ORIGINAL, layer);
            ok = it.Invoke() == kTfLiteOk;
            size_t offset = 0;
            for (size_t k = 0; k < it.outputs_size() && ok; ++k) {
                const auto* out = it.output(k);
                if (pass) ok = memcmp(saved + offset, out->data.raw, out->bytes) == 0;
                else memcpy(saved + offset, out->data.raw, out->bytes);
                offset += out->bytes;
            }
            if (pass && ok) {
                int n = rsed_conv_comparisons();
                applicable = n != 0;
                ok = n > 0;
                if (ok) ++checked;
            }
        }
    }
    rsed_conv_check_mode(tested, RSED_CONV_FAST, nullptr);
    heap_caps_free(saved);
    heap_caps_free(layer);
    printf("%s %s %d/%d %s\n", stem ? "STEM_CHECK" : "POINTWISE_CHECK", m.name, checked, probes,
           ok ? "byte_exact" : (applicable ? "failed" : "no_matching_layer"));
}
#endif

// One configuration: build the interpreter in `arena`, check outputs, time `runs` Invoke() calls.
// Returns arena_used_bytes (0 on failure).
static size_t run_config(const ModelEntry& m, uint8_t* arena, size_t size, const char* where, int cores,
                         bool profile)
{
    const tflite::Model* model = tflite::GetModel(m.model);
    tflite::MicroInterpreter it(model, resolver(), arena, size, nullptr, &g_profiler);
    if (it.AllocateTensors() != kTfLiteOk) {
        printf("SKIP %s %s %d does_not_fit_%uKB\n", m.name, where, cores, (unsigned)(size / 1024));
        return 0;
    }
    if (it.input(0)->bytes != m.golden_in_len) {
        printf("SKIP %s %s %d input_size_mismatch\n", m.name, where, cores);
        return 0;
    }
    const bool is_float = it.input(0)->type == kTfLiteFloat32;
    const int runs = is_float ? kRunsFloat : kRunsInt8;

    memcpy(it.input(0)->data.raw, m.golden_in, m.golden_in_len);
    int64_t t0 = esp_timer_get_time();
    if (it.Invoke() != kTfLiteOk) {
        printf("SKIP %s %s %d invoke_failed\n", m.name, where, cores);
        return 0;
    }
    int64_t first_us = esp_timer_get_time() - t0;
    char check[48];
    if (!check_outputs(it, m, check, sizeof check)) {
        printf("SKIP %s %s %d check_error_%s\n", m.name, where, cores, check);
        return 0;
    }
#ifdef RSED_BENCH_FRAME_MN06
    if (it.input(0)->bytes != mel_values || it.output(0)->bytes != tokens * classes) {
        printf("SKIP %s %s %d frame_mn06_tensor_size_mismatch\n", m.name, where, cores);
        return 0;
    }
    prepare_audio(it.input(0));
    int max_delta = 0;
    for (int j = 0; j < mel_values; ++j) {
        const auto expected = reinterpret_cast<const int8_t*>(m.golden_in)[j];
        max_delta = std::max(max_delta, std::abs(expected - it.input(0)->data.int8[j]));
    }
    printf("PCM_CHECK %s %d %d\n", m.name, cores, max_delta);
#endif
    int64_t us[std::max(kRunsInt8, kRunsFloat)];
    for (int r = 0; r < runs; r++) {
#ifndef RSED_BENCH_FRAME_MN06
        memcpy(it.input(0)->data.raw, m.golden_in, m.golden_in_len);
#endif
        int64_t s = esp_timer_get_time();
#ifdef RSED_BENCH_FRAME_MN06
        prepare_audio(it.input(0));
#endif
        if (it.Invoke() != kTfLiteOk) {
            printf("SKIP %s %s %d timed_invoke_failed\n", m.name, where, cores);
            return 0;
        }
#ifdef RSED_BENCH_FRAME_MN06
        aggregate_frame_logits(it.output(0));
#endif
        us[r] = esp_timer_get_time() - s;
    }
    std::sort(us, us + runs);
    double med = runs % 2 ? us[runs / 2] : 0.5 * (us[runs / 2 - 1] + us[runs / 2]);
    size_t used = it.arena_used_bytes();
    const double p95 = us[(95 * runs + 99) / 100 - 1] / 1000.0;
    printf("RESULT %s %s %d %u %.1f %.1f %.1f %.1f %d %s %.1f\n", m.name, where, cores, (unsigned)(used / 1024),
           first_us / 1000.0, med / 1000.0, us[0] / 1000.0, us[runs - 1] / 1000.0, runs, check, p95);
    if (profile) {
        memcpy(it.input(0)->data.raw, m.golden_in, m.golden_in_len);
        g_profiler.n = 0;
        g_profiler.enabled = true;
        it.Invoke();
        g_profiler.enabled = false;
        print_profile(m.name);
#ifdef RSED_STEM_BENCH
        if (!is_float) check_conv(it, m, RSED_CONV_STEM);
#endif
    }
#ifdef RSED_POINTWISE_BENCH
    if (cores == 2 && !is_float) check_conv(it, m, RSED_CONV_POINTWISE);
#endif
    return used;
}

static void bench_model(const ModelEntry& m)
{
    const uint32_t psram_caps = MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT;
    const uint32_t int_caps = MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT;
    const bool is_float = tflite::GetModel(m.model)->subgraphs()->Get(0)->tensors()->Get(
                              tflite::GetModel(m.model)->subgraphs()->Get(0)->inputs()->Get(0))->type() ==
                          tflite::TensorType_FLOAT32;

    // 1) PSRAM, single core: always fits, tells us the arena size.
    uint8_t* big = (uint8_t*)heap_caps_aligned_alloc(16, kPsramArena, psram_caps);
    size_t used = big ? run_config(m, big, kPsramArena, "psram", 1, false) : 0;
    heap_caps_free(big);
    if (!used) {
        return;
    }
    size_t need = (used + kArenaMargin + 15) & ~(size_t)15;

    // 2) Internal RAM, single core, when the arena fits in one block.
    bool internal_ok = false;
    size_t largest = heap_caps_get_largest_free_block(int_caps);
    if (need <= largest) {
        uint8_t* a = (uint8_t*)heap_caps_aligned_alloc(16, need, int_caps);
        internal_ok = a && run_config(m, a, need, "internal", 1, false);
        heap_caps_free(a);
    } else {
        printf("SKIP %s internal 1 needs_%uKB_largest_internal_block_%uKB\n", m.name, (unsigned)(need / 1024),
               (unsigned)(largest / 1024));
    }
    const char* best = internal_ok ? "internal" : "psram";
    const uint32_t best_caps = internal_ok ? int_caps : psram_caps;

    // 3) Profile once in the best placement, single core.
    uint8_t* a = (uint8_t*)heap_caps_aligned_alloc(16, need, best_caps);
    if (a) {
        printf("PROFILE %s %s\n", m.name, best);
        // The profiled configuration is reported again as a RESULT line; the host keeps the first.
        run_config(m, a, need, best, 1, true);
    }

    // 4) Dual core (ESP-NN splits int8 kernels across both cores), best placement.
    if (!is_float && a) {
        esp_nn_dual_core_enable();
        if (esp_nn_dual_core_active()) {
            run_config(m, a, need, best, 2, false);
        } else {
            printf("SKIP %s %s 2 dual_core_unavailable\n", m.name, best);
        }
        esp_nn_dual_core_disable();
    }
    heap_caps_free(a);
}

extern "C" void app_main(void)
{
#ifdef RSED_BENCH_FRAME_MN06
    audio_mel = static_cast<float*>(heap_caps_malloc(mel_values * sizeof(float), MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT));
    if (!audio_mel) {
        printf("frame_mn06 mel allocation failed\n");
        return;
    }
    rsed_mel_init();
#endif
    const size_t n_models = sizeof kModels / sizeof kModels[0];
    for (int pass = 1;; pass++) {
        vTaskDelay(pdMS_TO_TICKS(2000));
        printf("=== rsed bench start pass=%d models=%u ===\n", pass, (unsigned)n_models);
        print_board();
        for (size_t i = 0; i < n_models; i++) {
            bench_model(kModels[i]);
        }
        printf("=== rsed bench done pass=%d ===\n", pass);
    }
}
