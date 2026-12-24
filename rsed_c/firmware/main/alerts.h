// The alerts of the detect app: the list that the PC reads, and the alert pin.
// The analysis only reports what it heard. The alert task keeps the list and drives the pin.
#pragma once

static constexpr uint32_t kEvents = 256;

struct Event {
    uint32_t seconds;        // since power-on
    uint16_t sounds, loud;   // sounds: one bit per sound, and the profile in the top four bits
};

static Event g_events[kEvents];    // a ring, protected by KeptLock
static uint32_t g_event_first, g_event_next;
static int64_t g_alert_until;      // when the alert pin goes off (us), 0 while it is off

// What the analysis tells the alert task.
struct AlertNote {
    int64_t time;            // of the window, us since power-on
    uint16_t sounds, loud;   // new alerts for the list, as in Event. 0: none
    bool pin;                // hold the alert pin from `time`
    TaskHandle_t stop;       // not null: switch the pin off, then wake this task
};
static QueueHandle_t g_notes = xQueueCreate(16, sizeof(AlertNote));
static uint32_t g_notes_lost;      // notes that found the queue full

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

static void keep_event(int64_t now, uint16_t sounds, uint16_t loud)
{
    KeptLock lock;
    g_events[g_event_next++ % kEvents] = {(uint32_t)(now / 1000000), sounds, loud};
    if (g_event_next - g_event_first > kEvents) g_event_first = g_event_next - kEvents;
}

static void alert_task(void*)
{
    ESP_ERROR_CHECK(esp_task_wdt_add(nullptr));
    for (;;) {
        esp_task_wdt_reset();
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
        if (note.sounds) keep_event(note.time, note.sounds, note.loud);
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
