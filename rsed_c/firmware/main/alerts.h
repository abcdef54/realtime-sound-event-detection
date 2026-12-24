// The alerts of the detect app: the log in flash that the PC reads, and the alert pin.
// The analysis only reports what it heard. The alert task writes the log and drives the pin.
#pragma once
#include "alert_log.h"
#include "esp_random.h"

// Protects the log. The task that holds it can wait for the flash, so the analysis must not take it.
static SemaphoreHandle_t g_log_lock = xSemaphoreCreateMutex();

struct LogLock {
    LogLock() { xSemaphoreTake(g_log_lock, portMAX_DELAY); }
    ~LogLock() { xSemaphoreGive(g_log_lock); }
};

static const esp_partition_t* g_log_part;
static bool g_undated;             // the log has alerts of this power-on without a time
static int64_t g_alert_until;      // when the alert pin goes off (us), 0 while it is off

// What the analysis tells the alert task.
struct AlertNote {
    int64_t time;            // of the window, us since power-on
    uint16_t sounds, loud;   // new alerts: one bit per sound, and in `sounds` the profile in the top four bits. 0: none
    bool pin;                // hold the alert pin from `time`
    TaskHandle_t stop;       // not null: switch the pin off, then wake this task
};
static QueueHandle_t g_notes = xQueueCreate(16, sizeof(AlertNote));
static uint32_t g_notes_lost;      // notes that found the queue full
static uint32_t g_unwritten;       // alerts that the flash refused

static bool log_flash_read(uint32_t at, void* data, uint32_t bytes)
{
    return esp_partition_read(g_log_part, at, data, bytes) == ESP_OK;
}

static bool log_flash_write(uint32_t at, const void* data, uint32_t bytes)
{
    return esp_partition_write(g_log_part, at, data, bytes) == ESP_OK;
}

static bool log_flash_erase(uint32_t at)
{
    return esp_partition_erase_range(g_log_part, at, kLogSector) == ESP_OK;
}

// Identifies the names that the bits of an alert stand for. Another detector can have other names.
static uint16_t names_hash(void)
{
    uint32_t hash = 2166136261u;
    const auto add = [&](const char* name) {
        do hash = (hash ^ (uint8_t)*name) * 16777619u; while (*name++);
    };
    for (int i = 0; i < kCfg->n_hazards; i++) add(kCfg->hazards[i].key);
    for (int s = 0; s < kCfg->n_sites; s++) add(kCfg->sites[s].name);
    return hash ^ hash >> 16;
}

static void alerts_mount(void)
{
    g_log_part = esp_partition_find_first(ESP_PARTITION_TYPE_DATA, (esp_partition_subtype_t)0x40, "alerts");
    if (g_log_part && g_log_part->size == RSED_ALERT_LOG_BYTES) log_mount(esp_random(), names_hash());
}

static void alert_pin(bool on)
{
    if (g_mic.alert_pin >= 0) gpio_set_level((gpio_num_t)g_mic.alert_pin, on != (bool)g_mic.alert_low);
}

static void alert_pin_on(int64_t now)
{
    alert_pin(true);
    g_alert_until = now + g_mic.hold_s * 1000000LL;
}

static void alert_pin_off(void)
{
    alert_pin(false);
    g_alert_until = 0;
}

static void keep_alert(const AlertNote& note)
{
    const time_t now = time(nullptr);
    const uint32_t heard = now > kClockSet ? now - (esp_timer_get_time() - note.time) / 1000000 : 0;
    LogLock lock;
    if (!log_alert(note.time / 1000000, heard, note.sounds, note.loud)) g_unwritten++;
    else if (!heard) g_undated = true;
}

// The network gave the time after the first alerts. Write it down, because a power cut stops the count of the seconds.
static void date_alerts(void)
{
    const time_t now = time(nullptr);
    if (!g_undated || now <= kClockSet) return;
    LogLock lock;
    g_undated = !log_clock(esp_timer_get_time() / 1000000, now);
}

static void alert_task(void*)
{
    ESP_ERROR_CHECK(esp_task_wdt_add(nullptr));
    for (;;) {
        esp_task_wdt_reset();
        date_alerts();
        // Sleep until the next note, the end of the hold time, or one second for the watchdog.
        int64_t wait_us = 1000000;
        if (g_alert_until) {
            const int64_t left = g_alert_until - esp_timer_get_time();
            if (left <= 0) {
                alert_pin_off();
            } else if (left < wait_us) {
                wait_us = left;
            }
        }
        AlertNote note;
        if (xQueueReceive(g_notes, &note, pdMS_TO_TICKS(wait_us / 1000) + 1) != pdTRUE) continue;
        if (note.stop) {
            alert_pin_off();
            xTaskNotifyGive(note.stop);
            continue;
        }
        if (note.pin) alert_pin_on(note.time);
        if (note.sounds) keep_alert(note);
    }
}

// Switch the pin off and finish all earlier notes. Then the alert task leaves the pin alone until the next note,
// so the analysis can change the microphone settings, which include the pin.
static void alerts_stop(void)
{
    AlertNote note = {};
    note.stop = xTaskGetCurrentTaskHandle();
    xQueueSend(g_notes, &note, portMAX_DELAY);
    ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
}
