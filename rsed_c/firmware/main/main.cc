// rsed firmware, step 1: run each embedded TFLite model on the ESP32-S3 with TFLite Micro
// (ESP-NN kernels), check its outputs against the PC's TFLite Micro reference outputs for the
// same golden input, and time Invoke() with the tensor arena in internal RAM and in PSRAM.
//
// Models and golden files are staged by rsed_c/host/stage_models.py (see rsed_c/README.md).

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
#include "esp_psram.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "tensorflow/lite/micro/micro_interpreter.h"
#include "tensorflow/lite/micro/micro_mutable_op_resolver.h"
#include "tensorflow/lite/micro/schema/schema_generated.h"

#ifndef RSED_TIMED_RUNS
#define RSED_TIMED_RUNS 10  // timed Invoke() calls per model and arena placement (after 1 warm-up)
#endif

struct ModelEntry {
    const char* name;
    const uint8_t* model;
    const uint8_t* golden_in;
    size_t golden_in_len;
    const uint8_t* golden_out;
    size_t golden_out_len;
};

#include "model_table.inc"

static constexpr size_t kPsramArena = 4 * 1024 * 1024;
static constexpr size_t kInternalReserve = 24 * 1024;  // leave this much internal RAM for the system

using Resolver = tflite::MicroMutableOpResolver<20>;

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
        r.AddSub();
        ready = true;
    }
    return r;
}

static void print_board(void)
{
    esp_chip_info_t chip;
    esp_chip_info(&chip);
    uint32_t flash_bytes = 0;
    esp_flash_get_size(NULL, &flash_bytes);
    printf("\n=== rsed board ===\n");
    printf("ESP-IDF %s | ESP32-S3 rev v%d.%d, %d cores | flash %" PRIu32 " MB | psram %u MB\n",
           esp_get_idf_version(), chip.revision / 100, chip.revision % 100, chip.cores,
           flash_bytes / (1024 * 1024), (unsigned)(esp_psram_get_size() / (1024 * 1024)));
    printf("internal heap %u KB free, largest block %u KB\n",
           (unsigned)(heap_caps_get_free_size(MALLOC_CAP_INTERNAL) / 1024),
           (unsigned)(heap_caps_get_largest_free_block(MALLOC_CAP_INTERNAL) / 1024));
}

// Compare every output tensor with the golden bytes. Returns false on a size mismatch.
static bool check_outputs(tflite::MicroInterpreter& it, const ModelEntry& m, char* summary, size_t n)
{
    size_t off = 0;
    int worst_lsb = 0;
    float worst_abs = 0.f;
    bool is_float = false;
    for (size_t k = 0; k < it.outputs_size(); k++) {
        TfLiteTensor* t = it.output(k);
        if (off + t->bytes > m.golden_out_len) {
            snprintf(summary, n, "golden output too short");
            return false;
        }
        const uint8_t* g = m.golden_out + off;
        if (t->type == kTfLiteInt8) {
            for (size_t i = 0; i < t->bytes; i++) {
                int d = abs((int)t->data.int8[i] - (int)((const int8_t*)g)[i]);
                worst_lsb = std::max(worst_lsb, d);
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
        snprintf(summary, n, "golden size %u != outputs %u", (unsigned)m.golden_out_len, (unsigned)off);
        return false;
    }
    if (is_float) {
        snprintf(summary, n, "max |diff| %.2e vs PC", (double)worst_abs);
    } else {
        snprintf(summary, n, "max diff %d LSB vs PC", worst_lsb);
    }
    return true;
}

static void bench(const ModelEntry& m, bool internal)
{
    const char* where = internal ? "internal" : "psram";
    const tflite::Model* model = tflite::GetModel(m.model);
    if (model->version() != TFLITE_SCHEMA_VERSION) {
        printf("%-28s %-8s | bad schema version\n", m.name, where);
        return;
    }
    size_t size = internal ? heap_caps_get_largest_free_block(MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT)
                           : kPsramArena;
    if (internal) {
        size = size > kInternalReserve ? (size - kInternalReserve) & ~(size_t)15 : 0;
    }
    uint32_t caps = (internal ? MALLOC_CAP_INTERNAL : MALLOC_CAP_SPIRAM) | MALLOC_CAP_8BIT;
    uint8_t* arena = size ? (uint8_t*)heap_caps_aligned_alloc(16, size, caps) : nullptr;
    if (!arena) {
        printf("%-28s %-8s | cannot allocate %u KB arena\n", m.name, where, (unsigned)(size / 1024));
        return;
    }
    {
        tflite::MicroInterpreter it(model, resolver(), arena, size);
        if (it.AllocateTensors() != kTfLiteOk) {
            printf("%-28s %-8s | does not fit in %u KB\n", m.name, where, (unsigned)(size / 1024));
        } else if (it.input(0)->bytes != m.golden_in_len) {
            printf("%-28s %-8s | input %u bytes != golden %u\n", m.name, where, (unsigned)it.input(0)->bytes,
                   (unsigned)m.golden_in_len);
        } else {
            memcpy(it.input(0)->data.raw, m.golden_in, m.golden_in_len);
            int64_t t0 = esp_timer_get_time();
            TfLiteStatus st = it.Invoke();  // first run also warms the caches
            int64_t first_us = esp_timer_get_time() - t0;
            char check[64];
            if (st != kTfLiteOk) {
                printf("%-28s %-8s | Invoke failed\n", m.name, where);
            } else if (check_outputs(it, m, check, sizeof check)) {
                static int64_t us[64];
                int n = std::min(RSED_TIMED_RUNS, 64);
                for (int r = 0; r < n; r++) {
                    memcpy(it.input(0)->data.raw, m.golden_in, m.golden_in_len);
                    int64_t s = esp_timer_get_time();
                    it.Invoke();
                    us[r] = esp_timer_get_time() - s;
                }
                std::sort(us, us + n);
                double med = n ? (n % 2 ? us[n / 2] : 0.5 * (us[n / 2 - 1] + us[n / 2])) : (double)first_us;
                printf("%-28s %-8s | arena %4u KB | first %8.1f ms | median %8.1f ms (n=%d, min %.1f, max %.1f) | %s\n",
                       m.name, where, (unsigned)(it.arena_used_bytes() / 1024), first_us / 1000.0, med / 1000.0, n,
                       n ? us[0] / 1000.0 : 0.0, n ? us[n - 1] / 1000.0 : 0.0, check);
            } else {
                printf("%-28s %-8s | output check error: %s\n", m.name, where, check);
            }
        }
    }
    heap_caps_free(arena);
}

extern "C" void app_main(void)
{
    vTaskDelay(pdMS_TO_TICKS(1500));  // let the USB console reconnect before printing
    print_board();
    const size_t n_models = sizeof kModels / sizeof kModels[0];
    printf("=== rsed bench: %u model(s), %d timed runs each ===\n", (unsigned)n_models, RSED_TIMED_RUNS);
    for (size_t i = 0; i < n_models; i++) {
        bench(kModels[i], true);
        bench(kModels[i], false);
    }
    printf("=== rsed bench done ===\n");
    for (int n = 1;; n++) {
        vTaskDelay(pdMS_TO_TICKS(5000));
        printf("alive %d\n", n);
    }
}
