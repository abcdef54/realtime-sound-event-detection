// Standalone inference with INFO and optional benchmark windows on the same graph.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>
#include "driver/uart.h"
#include "esp_heap_caps.h"
#include "esp_ota_ops.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "psa/crypto.h"
#include "soc/soc_caps.h"
#if SOC_USB_SERIAL_JTAG_SUPPORTED
#include "driver/usb_serial_jtag.h"
#endif
#include "tensorflow/lite/micro/micro_interpreter.h"
#include "tensorflow/lite/micro/micro_mutable_op_resolver.h"
#include "tensorflow/lite/micro/schema/schema_generated.h"

// The desktop places this block at a sector boundary inside the same app slot.
static constexpr uint32_t offset = 0x90000, limit = 2 * 1024 * 1024;
struct Header {
    char magic[8];
    uint32_t bytes, samples, rate, window, hop, labels, last;
    float mean, deviation;
    char id[68];
    uint8_t digest[32];
};
static_assert(sizeof(Header) == 144);
static Header h;
static const int16_t *pcm;
static const float *thresholds;
static tflite::MicroMutableOpResolver<24> ops;
static tflite::MicroInterpreter *model;
static size_t reserved;
static char hash_text[65], block_hash[65];
static uint32_t windows, hits, peak_us, position, last_label;
static float last_score;
static const char *error = "init";

static const char *start()
{
    const auto *part = esp_ota_get_running_partition();
    if (!part || esp_partition_read(part, offset, &h, sizeof h) != ESP_OK ||
        memcmp(h.magic, "RSEDPCM1", 8) || !h.bytes || h.bytes > limit ||
        !h.samples || h.samples > limit || !h.rate || h.rate > 384000 ||
        !h.window || h.window > limit || !h.hop || h.hop > h.window ||
        !h.labels || h.labels > 4096 || h.last >= h.samples ||
        !std::isfinite(h.mean) || !std::isfinite(h.deviation) || h.deviation <= 0 ||
        !memchr(h.id, 0, sizeof h.id)) return "header";
    size_t graph_size = (h.bytes + 15) & ~15u;
    size_t length = graph_size + h.labels * 4 + h.samples * 2;
    const void *mapped = nullptr;
    esp_partition_mmap_handle_t handle;
    if (esp_partition_mmap(part, offset + sizeof h, length, ESP_PARTITION_MMAP_DATA,
                           &mapped, &handle) != ESP_OK) return "flash-map";
    const auto *graph = static_cast<const uint8_t *>(mapped);
    thresholds = reinterpret_cast<const float *>(graph + graph_size);
    pcm = reinterpret_cast<const int16_t *>(thresholds + h.labels);
    uint8_t digest[32];
    size_t n = 0;
    if (psa_crypto_init() != PSA_SUCCESS ||
        psa_hash_compute(PSA_ALG_SHA_256, graph, h.bytes, digest, sizeof digest, &n) != PSA_SUCCESS ||
        n != 32 || memcmp(digest, h.digest, 32)) return "model-sha256";
    for (unsigned i = 0; i < 32; i++) snprintf(hash_text + 2*i, 3, "%02x", digest[i]);
    psa_hash_operation_t hash = PSA_HASH_OPERATION_INIT;
    if (psa_hash_setup(&hash, PSA_ALG_SHA_256) != PSA_SUCCESS ||
        psa_hash_update(&hash, reinterpret_cast<const uint8_t*>(&h), sizeof h) != PSA_SUCCESS ||
        psa_hash_update(&hash, graph, length) != PSA_SUCCESS ||
        psa_hash_finish(&hash, digest, sizeof digest, &n) != PSA_SUCCESS) return "block-sha256";
    for (unsigned i = 0; i < 32; i++) snprintf(block_hash + 2*i, 3, "%02x", digest[i]);
    flatbuffers::Verifier check(graph, h.bytes);
    if (!tflite::VerifyModelBuffer(check) || tflite::GetModel(graph)->version() != TFLITE_SCHEMA_VERSION)
        return "tflite";
    unsigned caps = MALLOC_CAP_8BIT | (heap_caps_get_total_size(MALLOC_CAP_SPIRAM) ?
                                      MALLOC_CAP_SPIRAM : MALLOC_CAP_INTERNAL);
    size_t largest = heap_caps_get_largest_free_block(caps);
    if (largest < 32768) return "free-heap";
    reserved = std::min<size_t>(limit, largest - 24576);
    auto *arena = (uint8_t*)heap_caps_aligned_alloc(16, reserved, caps);
    if (!arena) return "arena";
    static tflite::MicroInterpreter runner(tflite::GetModel(graph), ops, arena, reserved);
    if (runner.AllocateTensors() != kTfLiteOk || runner.inputs_size() != 1 || runner.outputs_size() != 1)
        return "allocate-tensors";
    auto *in = runner.input(0), *out = runner.output(0);
    if (in->type != kTfLiteInt8 || out->type != kTfLiteInt8 || in->bytes != h.window ||
        out->bytes != h.labels || !(in->params.scale > 0) || !(out->params.scale > 0)) return "tensor-shape";
    model = &runner;
    return nullptr;
}

static void infer()
{
    int64_t before = esp_timer_get_time();
    auto *in = model->input(0);
    for (unsigned i = 0; i < h.window; ++i) {
        float v = position + i < h.samples ? pcm[position+i] / 32768.f : 0;
        float q = nearbyintf(((v - h.mean) / h.deviation) / in->params.scale) + in->params.zero_point;
        in->data.int8[i] = (int8_t)std::clamp(q, -128.f, 127.f);
    }
    if (model->Invoke() != kTfLiteOk) {
        error = "invoke";
        return;
    }
    auto *out = model->output(0);
    bool hit = false;
    for (unsigned i = 0; i < h.labels; i++) {
        float score = (out->data.int8[i] - out->params.zero_point) * out->params.scale;
        if (score >= thresholds[i]) hit = true;
        if (!i || score > last_score) {
            last_label = i;
            last_score = score;
        }
    }
    windows++;
    hits += hit;
    peak_us = std::max(peak_us, uint32_t(esp_timer_get_time() - before));
    position = position == h.last ? 0 : std::min(position + h.hop, h.last);
}

static int receive(bool usb, void *data, size_t n, TickType_t wait)
{
#if SOC_USB_SERIAL_JTAG_SUPPORTED
    if (usb) return usb_serial_jtag_read_bytes(data, n, wait);
#endif
    return uart_read_bytes(UART_NUM_0, data, n, wait);
}

static bool send_bytes(bool usb, const void *data, size_t n)
{
    auto p = static_cast<const uint8_t *>(data);
    while (n) {
        int sent;
#if SOC_USB_SERIAL_JTAG_SUPPORTED
        if (usb) sent = usb_serial_jtag_write_bytes(p, n, pdMS_TO_TICKS(500));
        else
#endif
        sent = uart_write_bytes(UART_NUM_0, p, n);
        if (sent <= 0) return false;
        p += sent;
        n -= sent;
    }
    return true;
}

// Handle a single host window synchronously. No persistent mode change, even
// if the host disconnects or cancels a benchmark partway through a transfer.
static void benchmark(bool usb, uint32_t n)
{
    uint32_t accepted = !error && n == model->input(0)->bytes ? n : 0;
    if (!send_bytes(usb, "RSIN", 4) || !send_bytes(usb, &accepted, 4) || !accepted) return;
    auto dst = model->input(0)->data.int8;
    while (n) {
        int got = receive(usb, dst, std::min<uint32_t>(n, 1024), pdMS_TO_TICKS(1500));
        if (got <= 0) return;
        dst += got;
        n -= got;
    }
    int64_t start_us = esp_timer_get_time();
    bool ok = model->Invoke() == kTfLiteOk;
    uint32_t elapsed = esp_timer_get_time() - start_us;
    uint32_t count = ok ? model->output(0)->bytes : 0;
    if (!send_bytes(usb, "RSOU", 4) || !send_bytes(usb, &count, 4) || !ok) return;
    if (send_bytes(usb, &elapsed, 4)) send_bytes(usb, model->output(0)->data.int8, count);
}

static void reply(bool usb)
{
    char buf[1024];
    int n = snprintf(buf + 8, sizeof buf - 8,
        "detector Standalone INT8\nstandalone 1\nsite 0 local\nhazard 0 waveform\n"
        "model_ok %u\nmodel_id %.64s\nmodel_sha256 %s\nstate %s\nsource flash-pcm\n"
        "usb_invoke 1\nchip " CONFIG_IDF_TARGET "\nblock_sha256 %s\n"
        "windows %lu\nhits %lu\npeak_us %lu\nhop_us %lu\ntop_index %lu\ntop_score %.6g\n"
        "uptime_ms %lu\narena %u\narena_reserved %u\npsram_total %u\npsram_free %u\ninference_cores 1\n",
        error ? 0u : 1u, h.id, hash_text, error ? error : "running", block_hash,
        (unsigned long)windows, (unsigned long)hits, (unsigned long)peak_us,
        (unsigned long)(h.rate ? 1000000ULL * h.hop / h.rate : 0), (unsigned long)last_label, last_score,
        (unsigned long)(esp_timer_get_time()/1000),
        model ? unsigned(model->arena_used_bytes()) : 0, unsigned(reserved),
        unsigned(heap_caps_get_total_size(MALLOC_CAP_SPIRAM)), unsigned(heap_caps_get_free_size(MALLOC_CAP_SPIRAM)));
    if (n <= 0 || n >= int(sizeof buf - 8)) return;
    memcpy(buf, "RSIF", 4);
    memcpy(buf + 4, &n, 4);
    send_bytes(usb, buf, n+8);
}

struct Reader {
    uint8_t buf[16];
    unsigned pos = 0;
    void poll(bool usb) {
        uint8_t data[64];
        int count = receive(usb, data, sizeof data, 0);
        for (int i = 0; i < count; ++i) {
            if (pos < 4 && data[i] != "RSRQ"[pos]) {
                pos = data[i] == 'R';
                continue;
            }
            buf[pos++] = data[i];
            if (pos == sizeof buf) {
                uint32_t cmd, length;
                memcpy(&cmd, buf + 4, 4);
                memcpy(&length, buf + 8, 4);
                if (cmd == 1) reply(usb);
                else if (cmd == 9) benchmark(usb, length);
                pos = 0;
            }
        }
    }
};

extern "C" void app_main(void)
{
    bool uart = uart_driver_install(UART_NUM_0, 512, 2048, 0, nullptr, 0) == ESP_OK;
    if (uart) uart_set_baudrate(UART_NUM_0, 115200);
    Reader serial;
#if SOC_USB_SERIAL_JTAG_SUPPORTED
    usb_serial_jtag_driver_config_t cfg = USB_SERIAL_JTAG_DRIVER_CONFIG_DEFAULT();
    cfg.rx_buffer_size = 4096;
    cfg.tx_buffer_size = 2048;
    bool native = usb_serial_jtag_driver_install(&cfg) == ESP_OK;
    Reader usb;
#endif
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
    error = start();
    int64_t next = 0;
    for (;;) {
        if (!error && esp_timer_get_time() >= next) {
            next = esp_timer_get_time() + 1000000LL * h.hop / h.rate;
            infer();
        }
        if (uart) serial.poll(false);
#if SOC_USB_SERIAL_JTAG_SUPPORTED
        if (native) usb.poll(true);
#endif
        vTaskDelay(1);
    }
}
