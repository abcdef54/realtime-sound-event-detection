// The alerts of the detect app: the list that the PC reads, and the alert pin.
#pragma once

static constexpr uint32_t kEvents = 256;

struct Event {
    uint32_t seconds;        // since power-on
    uint16_t sounds, loud;   // sounds: one bit per sound, and the profile in the top four bits
};

static Event g_events[kEvents];    // a ring, protected by KeptLock
static uint32_t g_event_first, g_event_next;
static int64_t g_alert_until;      // when the alert pin goes off (us), 0 while it is off

static void alert_pin(bool on)
{
    if (g_mic.alert_pin >= 0) gpio_set_level((gpio_num_t)g_mic.alert_pin, on != (bool)g_mic.alert_low);
}

static void alert_pin_on(int64_t now)
{
    alert_pin(true);
    g_alert_until = now + g_mic.hold_s * 1000000LL;
}

static void alert_pin_check(void)
{
    if (!g_alert_until || esp_timer_get_time() < g_alert_until) return;
    alert_pin(false);
    g_alert_until = 0;
}

static void keep_event(int64_t now, uint16_t sounds, uint16_t loud)
{
    KeptLock lock;
    g_events[g_event_next++ % kEvents] = {(uint32_t)(now / 1000000), sounds, loud};
    if (g_event_next - g_event_first > kEvents) g_event_first = g_event_next - kEvents;
}
