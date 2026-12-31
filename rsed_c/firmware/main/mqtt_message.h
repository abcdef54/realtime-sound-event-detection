// The topics and the messages for the server. Change them here for a server with other rules.
// This file knows nothing about the chip, so a PC can test it.
#pragma once
#include <stdarg.h>
#include <stdio.h>
#include <time.h>

#include "alert_log.h"
#include "rsed_detector.h"

// Text that never runs over its end. All names come from the firmware, so nothing needs an escape.
struct Text {
    char data[768];
    size_t length;
};

__attribute__((format(printf, 2, 3))) static void add(Text& text, const char* format, ...)
{
    va_list args;
    va_start(args, format);
    const int n = vsnprintf(text.data + text.length, sizeof text.data - text.length, format, args);
    va_end(args);
    if (n > 0) text.length += n;
    if (text.length >= sizeof text.data) text.length = sizeof text.data - 1;
}

static void topic(char (&out)[32], uint32_t device, const char* kind)
{
    snprintf(out, sizeof out, "rsed/%08x/%s", (unsigned)device, kind);
}

// ISO 8601 in UTC, or null while the board does not know the time
static void add_time(Text& text, uint32_t seconds)
{
    const time_t when = seconds;
    struct tm utc;
    char iso[24];
    if (!seconds || !gmtime_r(&when, &utc)) {
        add(text, ",\"time\":null");
        return;
    }
    strftime(iso, sizeof iso, "%Y-%m-%dT%H:%M:%SZ", &utc);
    add(text, ",\"time\":\"%s\"", iso);
}

static void add_sounds(Text& text, const rsed_detector_cfg_t& cfg, const char* key, uint32_t bits)
{
    const char* comma = "";
    add(text, ",\"%s\":[", key);
    for (int i = 0; i < cfg.n_hazards; i++) {
        if (!(bits >> i & 1)) continue;
        add(text, "%s\"%s\"", comma, cfg.hazards[i].key);
        comma = ",";
    }
    add(text, "]");
}

// `id` stays the same when the board sends an alert again, also after a restart.
// A test has no sounds, so a program that does not know the field "test" raises no alarm.
static void alert_message(Text& text, const rsed_detector_cfg_t& cfg, uint32_t device, uint32_t number, const LogAlert& alert,
                          bool test = false)
{
    const uint32_t sounds = alert.sounds & 0xFFF, site = alert.sounds >> 12;
    text.length = 0;
    add(text, "{\"id\":\"%08x-%08x-%s%u\",\"device\":\"%08x\"", (unsigned)device, (unsigned)alert.boot, test ? "test" : "",
        (unsigned)number, (unsigned)device);
    add_time(text, alert.time);
    add_sounds(text, cfg, "sounds", sounds);
    add_sounds(text, cfg, "silenced", sounds & ~alert.loud);
    add(text, ",\"profile\":\"%s\",\"detector\":\"%s\",\"uptime_s\":%u%s}", site < (uint32_t)cfg.n_sites ? cfg.sites[site].name : "",
        cfg.name, (unsigned)alert.seconds, test ? ",\"test\":true" : "");
}
