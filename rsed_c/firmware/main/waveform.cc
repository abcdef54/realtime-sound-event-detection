// Host-assisted waveform inference. Only trusted models are sent over native USB.
// INFO (1), LOAD (8, TFL3 bytes), INVOKE (9, one signed INT8 input).
#include <stdio.h>
#include <string.h>
#include "esp_heap_caps.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "psa/crypto.h"
#include "tensorflow/lite/micro/micro_interpreter.h"
#include "tensorflow/lite/micro/micro_mutable_op_resolver.h"
#include "tensorflow/lite/micro/schema/schema_generated.h"
#include "usb_frames.h"

static constexpr size_t capacity = 2 * 1024 * 1024;
static tflite::MicroMutableOpResolver<24> ops;
static tflite::MicroInterpreter* model;
static uint8_t *graph, *arena;

static void info()
{
    char text[768];
    unsigned len = snprintf(text, sizeof text,
        "detector RSED Waveform v1\nwaveform 1\nhazard 0 custom\nsite 0 host\n"
        "model_ok 1\ninference_cores 1\narena %u\narena_reserved %u\n"
        "internal_total %u\ninternal_free %u\npsram_total %u\npsram_free %u\n",
        model ? unsigned(model->arena_used_bytes()) : 0, unsigned(capacity),
        unsigned(heap_caps_get_total_size(MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT)),
        unsigned(heap_caps_get_free_size(MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT)),
        unsigned(heap_caps_get_total_size(MALLOC_CAP_SPIRAM)),
        unsigned(heap_caps_get_free_size(MALLOC_CAP_SPIRAM)));
    write_exact("RSIF", 4);
    write_u32(len);
    write_exact(text, len);
}

static void load(uint32_t n)
{
    write_exact("RSLD", 4);
    if (!graph || !arena || n < 8 || n > capacity) {
        write_u32(0);
        return;
    }
    write_u32(n);
    delete model;
    model = nullptr;
    read_exact(graph, n);
    flatbuffers::Verifier verifier(graph, n);
    unsigned char digest[32];
    size_t size = 0;
    if (tflite::VerifyModelBuffer(verifier) && tflite::GetModel(graph)->version() == TFLITE_SCHEMA_VERSION &&
        psa_hash_compute(PSA_ALG_SHA_256, graph, n, digest, sizeof digest, &size) == PSA_SUCCESS) {
        model = new tflite::MicroInterpreter(tflite::GetModel(graph), ops, arena, capacity);
        if (model->AllocateTensors() == kTfLiteOk && model->inputs_size() == 1 && model->outputs_size() == 1 &&
            model->input(0)->type == kTfLiteInt8 && model->output(0)->type == kTfLiteInt8) {
            write_exact("RSMD", 4);
            write_u32(model->arena_used_bytes());
            write_exact(digest, sizeof digest);
            return;
        }
        delete model;
        model = nullptr;
    }
    write_exact("RSMD", 4);
    write_u32(0);
}

static void invoke(uint32_t n)
{
    write_exact("RSIN", 4);
    if (!model || n != model->input(0)->bytes || !n) {
        write_u32(0);
        return;
    }
    write_u32(n);
    read_exact(model->input(0)->data.int8, n);
    int64_t start = esp_timer_get_time();
    bool ok = model->Invoke() == kTfLiteOk;
    uint32_t elapsed = esp_timer_get_time() - start;
    write_exact("RSOU", 4);
    write_u32(ok ? model->output(0)->bytes : 0);
    if (ok) {
        write_u32(elapsed);
        write_exact(model->output(0)->data.int8, model->output(0)->bytes);
    }
}

extern "C" void app_main(void)
{
    ops.AddFullyConnected();
    ops.AddReshape();
    ops.AddSoftmax();
    ops.AddConv2D();
    ops.AddDepthwiseConv2D();
    ops.AddMean();
    ops.AddMaxPool2D();
    ops.AddAveragePool2D();
    ops.AddAdd();
    ops.AddMul();
    ops.AddLogistic();
    ops.AddRelu();
    ops.AddRelu6();
    ops.AddPad();
    ops.AddQuantize();
    ops.AddConcatenation();
    ops.AddReduceMax();
    ops.AddReduceMin();
    ops.AddNeg();
    ops.AddAbs();
    ops.AddHardSwish();
    psa_crypto_init();
    graph = (uint8_t*)heap_caps_aligned_alloc(16, capacity, MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
    arena = (uint8_t*)heap_caps_aligned_alloc(16, capacity, MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
    esp_log_level_set("*", ESP_LOG_NONE);
    usb_serial_jtag_driver_config_t cfg = USB_SERIAL_JTAG_DRIVER_CONFIG_DEFAULT();
    cfg.rx_buffer_size = cfg.tx_buffer_size = 16384;
    ESP_ERROR_CHECK(usb_serial_jtag_driver_install(&cfg));
    for (;;) {
        wait_magic();
        uint32_t cmd = read_u32(), n = read_u32();
        read_u32();
        if (cmd == 1) info();
        else if (cmd == 8) load(n);
        else if (cmd == 9) invoke(n);
    }
}
