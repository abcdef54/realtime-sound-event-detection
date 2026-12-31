// Microphone on the board: I2S or PDM at 32 kHz, kept as 10 ms blocks of int16 audio in PSRAM.
// One task fills the ring. The main task and USB only read it, so no lock is needed.
#pragma once
#include <atomic>
#include <math.h>
#include <string.h>

#include "driver/gpio.h"
#include "driver/i2s_pdm.h"
#include "driver/i2s_std.h"
#include "esp_heap_caps.h"
#include "esp_partition.h"
#include "esp_task_wdt.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "freertos/task.h"
#include "nvs.h"
#include "nvs_flash.h"

enum { kMicNone = 0, kMicI2s = 1, kMicPdm = 2 };

// Sent over USB and stored in NVS as it is.
struct MicConfig {
    uint8_t source;
    uint8_t right;        // slot of the microphone: 0 left, 1 right
    int8_t clk, ws, din;  // I2S bit clock or PDM clock, I2S word select, data
    uint8_t gain_db;
    uint8_t site;         // profile of the alerts
    int8_t alert_pin;     // -1: none
    uint8_t alert_low;    // 1: the pin is low during an alert
    uint8_t hold_s;
    uint16_t muted;       // bit i: sound i is logged without the alert pin
    uint8_t reserved[4];
};
static_assert(sizeof(MicConfig) == 16, "The PC sends 16 bytes");

static constexpr int kMicRate = 32000;
static constexpr int kBlock = 320;                // 10 ms
static constexpr uint32_t kRingBlocks = 4096;     // 41 s. A power of two, because block numbers wrap at 2^32.
static constexpr uint32_t kSettleBlocks = 50;     // Microphones need time after their clock starts.

static MicConfig g_mic = {kMicNone, 0, -1, -1, -1, 0, 0, -1, 0, 5, 0, {}};
static int16_t* g_ring;
static std::atomic<uint32_t> g_blocks;            // blocks written since boot
static std::atomic<uint32_t> g_overflows;         // DMA buffers lost before the task could read them
static std::atomic<bool> g_capture;
static SemaphoreHandle_t g_capture_done;
static i2s_chan_handle_t g_rx, g_test_tx;
static bool g_mic_failed;

// Free on every ESP32-S3 module with octal PSRAM. The others serve flash, PSRAM, USB, UART0 or the boot mode.
static bool pin_ok(int pin)
{
    return (pin >= 1 && pin <= 18) || pin == 21 || (pin >= 38 && pin <= 42) || pin == 47 || pin == 48;
}

static bool config_ok(const MicConfig& c)
{
    const int pins[] = {c.source ? c.clk : -1, c.source == kMicI2s ? c.ws : -1, c.source ? c.din : -1, c.alert_pin};
    for (int i = 0; i < 4; i++) {
        const bool needed = i < 3 && c.source && !(i == 1 && c.source == kMicPdm);
        if (pins[i] == -1 ? needed : !pin_ok(pins[i])) return false;
        for (int j = 0; j < i; j++) {
            if (pins[i] != -1 && pins[i] == pins[j]) return false;
        }
    }
    return c.source <= kMicPdm && c.right <= 1 && c.alert_low <= 1 && c.gain_db <= 60 && c.hold_s >= 1 && c.hold_s <= 60;
}

static void capture_task(void*)
{
    static int32_t raw[kBlock];
    const bool wide = g_mic.source == kMicI2s;  // 24-bit samples at the top of 32-bit slots. PDM gives int16.
    const size_t bytes = kBlock * (wide ? sizeof(int32_t) : sizeof(int16_t));
    const float gain = powf(10.0f, g_mic.gain_db / 20.0f) / (wide ? 65536.0f : 1.0f);
    float last_in = 0, last_out = 0;
    uint32_t settle = kSettleBlocks;
    esp_task_wdt_add(nullptr);
    while (g_capture) {
        size_t got = 0;
        if (i2s_channel_read(g_rx, raw, bytes, &got, pdMS_TO_TICKS(200)) != ESP_OK || got != bytes) continue;
        esp_task_wdt_reset();  // Only audio counts as progress. The clock runs even without a microphone.
        int16_t* out = g_ring + (g_blocks % kRingBlocks) * kBlock;
        for (int i = 0; i < kBlock; i++) {
            const float in = (wide ? (float)raw[i] : (float)((const int16_t*)raw)[i]) * gain;
            if (settle) {
                last_in = in;
                continue;
            }
            // MEMS microphones have a constant offset. Remove it below 10 Hz.
            last_out = in - last_in + 0.998f * last_out;
            last_in = in;
            out[i] = (int16_t)lrintf(last_out < -32768.0f ? -32768.0f : last_out > 32767.0f ? 32767.0f : last_out);
        }
        if (settle) {
            settle--;
        } else {
            g_blocks++;
        }
    }
    esp_task_wdt_delete(nullptr);
    xSemaphoreGive(g_capture_done);
    vTaskDelete(nullptr);
}

static bool IRAM_ATTR on_overflow(i2s_chan_handle_t, i2s_event_data_t*, void*)
{
    g_overflows++;
    return false;
}

static void release_pin(int pin)
{
    if (pin_ok(pin)) gpio_reset_pin((gpio_num_t)pin);
}

static void mic_stop(void)
{
    if (g_rx) {
        g_capture = false;
        xSemaphoreTake(g_capture_done, portMAX_DELAY);
        i2s_channel_disable(g_rx);
        i2s_del_channel(g_rx);
        g_rx = nullptr;
    }
    if (g_mic.source) {
        release_pin(g_mic.clk);
        release_pin(g_mic.din);
        if (g_mic.source == kMicI2s) release_pin(g_mic.ws);
    }
    release_pin(g_mic.alert_pin);
    g_mic_failed = false;
}

static esp_err_t mic_open(void)
{
    i2s_chan_config_t channel = I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_0, I2S_ROLE_MASTER);  // Only I2S0 reads PDM.
    channel.dma_desc_num = 10;  // 100 ms, longer than a flash erase
    channel.dma_frame_num = kBlock;
    esp_err_t err = i2s_new_channel(&channel, nullptr, &g_rx);
    if (err != ESP_OK) return err;
    const gpio_num_t clk = (gpio_num_t)g_mic.clk, din = (gpio_num_t)g_mic.din;
    if (g_mic.source == kMicI2s) {
        i2s_std_config_t cfg = {};
        cfg.clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(kMicRate);
        cfg.slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_32BIT, I2S_SLOT_MODE_MONO);
        cfg.slot_cfg.slot_mask = g_mic.right ? I2S_STD_SLOT_RIGHT : I2S_STD_SLOT_LEFT;
        cfg.gpio_cfg.mclk = cfg.gpio_cfg.dout = I2S_GPIO_UNUSED;
        cfg.gpio_cfg.bclk = clk;
        cfg.gpio_cfg.ws = (gpio_num_t)g_mic.ws;
        cfg.gpio_cfg.din = din;
        err = i2s_channel_init_std_mode(g_rx, &cfg);
    } else {
        i2s_pdm_rx_config_t cfg = {};
        cfg.clk_cfg = I2S_PDM_RX_CLK_DEFAULT_CONFIG(kMicRate);
        cfg.slot_cfg = I2S_PDM_RX_SLOT_PCM_FMT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_MONO);
        cfg.slot_cfg.slot_mask = g_mic.right ? I2S_PDM_SLOT_RIGHT : I2S_PDM_SLOT_LEFT;
        cfg.gpio_cfg.clk = clk;
        cfg.gpio_cfg.din = din;
        err = i2s_channel_init_pdm_rx_mode(g_rx, &cfg);
    }
    if (err == ESP_OK) {
        gpio_set_pull_mode(din, GPIO_PULLDOWN_ONLY);  // A missing microphone reads as silence.
        i2s_event_callbacks_t events = {};
        events.on_recv_q_ovf = on_overflow;
        i2s_channel_register_event_callback(g_rx, &events, nullptr);
        err = i2s_channel_enable(g_rx);
    }
    if (err != ESP_OK) {
        i2s_del_channel(g_rx);
        g_rx = nullptr;
    }
    return err;
}

static bool mic_start(const MicConfig& config)
{
    mic_stop();
    g_mic = config;
    if (g_mic.alert_pin >= 0) {
        gpio_set_level((gpio_num_t)g_mic.alert_pin, g_mic.alert_low);
        gpio_set_direction((gpio_num_t)g_mic.alert_pin, GPIO_MODE_INPUT_OUTPUT);  // INFO reads it back.
    }
    if (!g_mic.source) return true;
    if (!g_ring) g_ring = (int16_t*)heap_caps_malloc(kRingBlocks * kBlock * sizeof(int16_t), MALLOC_CAP_SPIRAM);
    if (!g_capture_done) g_capture_done = xSemaphoreCreateBinary();
    g_mic_failed = !g_ring || !g_capture_done || mic_open() != ESP_OK;
    if (g_mic_failed) return false;
    g_capture = true;
    // Inference runs on core 0.
    if (xTaskCreatePinnedToCore(capture_task, "mic", 4096, nullptr, 10, nullptr, 1) != pdPASS) {
        xSemaphoreGive(g_capture_done);
        mic_stop();
        g_mic_failed = true;
    }
    return !g_mic_failed;
}

// The settings partition stays untouched until the user saves a setting, so that a new board still equals its backup.
static bool settings_blank(const esp_partition_t* part)
{
    static uint32_t words[256];
    for (size_t at = 0; at < part->size; at += sizeof words) {
        if (esp_partition_read(part, at, words, sizeof words) != ESP_OK) return true;
        for (uint32_t word : words) {
            if (word != UINT32_MAX) return false;
        }
    }
    return true;
}

static const esp_partition_t* settings(void)
{
    return esp_partition_find_first(ESP_PARTITION_TYPE_DATA, ESP_PARTITION_SUBTYPE_DATA_NVS, NVS_DEFAULT_PART_NAME);
}

static bool config_load(MicConfig* config)
{
    const esp_partition_t* part = settings();
    nvs_handle_t nvs;
    if (!part || settings_blank(part) || nvs_flash_init() != ESP_OK || nvs_open("rsed", NVS_READONLY, &nvs) != ESP_OK) {
        return false;
    }
    MicConfig found;
    size_t len = sizeof found;
    const bool ok = nvs_get_blob(nvs, "mic", &found, &len) == ESP_OK && len == sizeof found && config_ok(found);
    nvs_close(nvs);
    if (ok) *config = found;
    return ok;
}

static bool config_save(const MicConfig& config)
{
    if (!settings()) return false;
    esp_err_t err = nvs_flash_init();
    if (err == ESP_ERR_NVS_NO_FREE_PAGES || err == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        err = nvs_flash_erase() == ESP_OK ? nvs_flash_init() : ESP_FAIL;
    }
    nvs_handle_t nvs;
    if (err != ESP_OK || nvs_open("rsed", NVS_READWRITE, &nvs) != ESP_OK) return false;
    const bool ok = nvs_set_blob(nvs, "mic", &config, sizeof config) == ESP_OK && nvs_commit(nvs) == ESP_OK;
    nvs_close(nvs);
    return ok;
}

// A stand-in for a microphone. I2S1 sends recorded frames to the data pin, and I2S0 reads them from the same pin.
static int32_t* g_test_frames;
static size_t g_test_bytes;
static std::atomic<bool> g_testing;

static void test_task(void*)
{
    for (size_t at = 0; g_testing;) {
        size_t put = 0;
        i2s_channel_write(g_test_tx, (const uint8_t*)g_test_frames + at, g_test_bytes - at > 2560 ? 2560 : g_test_bytes - at,
                          &put, pdMS_TO_TICKS(200));
        at = at + put >= g_test_bytes ? 0 : at + put;
    }
    xSemaphoreGive(g_capture_done);
    vTaskDelete(nullptr);
}

static void test_stop(void)
{
    if (g_test_tx) {
        g_testing = false;
        // Both tasks give this semaphore. Only this one is stopping now.
        xSemaphoreTake(g_capture_done, portMAX_DELAY);
        i2s_channel_disable(g_test_tx);
        i2s_del_channel(g_test_tx);
        g_test_tx = nullptr;
    }
    heap_caps_free(g_test_frames);
    g_test_frames = nullptr;
}

static bool test_start(void)
{
    const bool pdm = g_mic.source == kMicPdm;
    // An I2S microphone follows the clocks of the board. The PDM bits only need the same clock rate, 64 x 32 kHz.
    i2s_chan_config_t channel = I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_1, pdm ? I2S_ROLE_MASTER : I2S_ROLE_SLAVE);
    if (!g_rx || i2s_new_channel(&channel, &g_test_tx, nullptr) != ESP_OK) return false;
    i2s_std_config_t cfg = {};
    cfg.clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(kMicRate);
    cfg.slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_32BIT, I2S_SLOT_MODE_STEREO);
    cfg.gpio_cfg.mclk = cfg.gpio_cfg.din = I2S_GPIO_UNUSED;
    cfg.gpio_cfg.bclk = pdm ? I2S_GPIO_UNUSED : (gpio_num_t)g_mic.clk;
    cfg.gpio_cfg.ws = pdm ? I2S_GPIO_UNUSED : (gpio_num_t)g_mic.ws;
    cfg.gpio_cfg.dout = (gpio_num_t)g_mic.din;
    if (i2s_channel_init_std_mode(g_test_tx, &cfg) == ESP_OK && i2s_channel_enable(g_test_tx) == ESP_OK) {
        g_testing = true;
        if (xTaskCreatePinnedToCore(test_task, "test", 4096, nullptr, 9, nullptr, 1) == pdPASS) return true;
        i2s_channel_disable(g_test_tx);
    }
    i2s_del_channel(g_test_tx);
    g_test_tx = nullptr;
    return false;
}
