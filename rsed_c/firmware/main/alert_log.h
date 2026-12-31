// The alerts in flash. They stay there without power until their readers confirm them.
//
// The PC and the server read the log separately. An alert that one of them has can still be new to the other.
//
// The log is a ring of 32-byte records. A record is written once and never changed. The position of a record is its order
// modulo the number of slots, and a checksum covers it, so a power cut can only spoil the record that is being written.
// The oldest sector is erased before the log needs it. This file knows nothing about the chip, so a PC can test it.
#pragma once
#include <stddef.h>
#include <stdint.h>
#include <string.h>

// The program that includes this file defines these. They return false when the flash refuses.
static bool log_flash_read(uint32_t at, void* data, uint32_t bytes);
static bool log_flash_write(uint32_t at, const void* data, uint32_t bytes);
static bool log_flash_erase(uint32_t at);  // one sector

#ifndef RSED_ALERT_LOG_BYTES
#define RSED_ALERT_LOG_BYTES 0x40000
#endif

enum : uint8_t {
    kLogAlert = 1,
    kLogDone = 2,   // the PC has all alerts before `number`
    kLogClock = 3,  // `time` belongs to `seconds`. It dates the earlier alerts of the same power-on
    kLogSent = 4,   // the server has all alerts before `number`
};

enum LogReader { kReaderPc, kReaderServer, kReaders };
static constexpr uint8_t kLogConfirm[kReaders] = {kLogDone, kLogSent};

struct LogRecord {
    uint32_t order;     // counts the records
    uint8_t kind, reserved;
    uint16_t names;     // identifies the list of sounds and profiles that the bits of `sounds` stand for
    uint32_t number;    // counts the alerts
    uint32_t boot;      // a random number for each power-on
    uint32_t seconds;   // since that power-on
    uint32_t time;      // seconds since 1970 (UTC), 0: not known
    uint16_t sounds, loud;
    uint32_t crc;
};
static_assert(sizeof(LogRecord) == 32, "Records must not cross a sector");

// What a reader gets
struct LogAlert {
    uint32_t time, seconds;
    uint16_t sounds, loud;
    uint32_t boot;
};
static_assert(sizeof(LogAlert) == 16, "The PC reads 16 bytes");

static constexpr uint32_t kLogSector = 4096, kLogPerSector = kLogSector / sizeof(LogRecord);
static constexpr uint32_t kLogSlots = RSED_ALERT_LOG_BYTES / sizeof(LogRecord);

// What one reader still has to read
struct LogUnread {
    uint32_t from;   // no unread alert is before this order
    uint32_t first;  // unread alerts: first <= number < end of the log
    uint32_t lost;   // unread alerts that new ones replaced since power-on
};

struct AlertLog {
    bool ok;
    uint16_t names;
    uint32_t boot;
    uint32_t next;         // order of the next record
    uint32_t end;          // number of the next alert
    LogUnread unread[kReaders];
};
static AlertLog g_log;

static uint32_t log_crc(const LogRecord& r)
{
    uint32_t crc = UINT32_MAX;
    const uint8_t* byte = (const uint8_t*)&r;
    for (size_t i = 0; i < offsetof(LogRecord, crc); i++) {
        crc ^= byte[i];
        for (int bit = 0; bit < 8; bit++) crc = crc >> 1 ^ (crc & 1 ? 0xEDB88320u : 0);
    }
    return ~crc;
}

static bool log_blank(const LogRecord& r)
{
    const uint8_t* byte = (const uint8_t*)&r;
    for (size_t i = 0; i < sizeof r; i++) {
        if (byte[i] != 0xFF) return false;
    }
    return true;
}

// Give `visit` each slot from `order` up to `end`, with the record or null for a blank or spoiled slot.
template <typename Visit>
static bool log_scan(uint32_t order, uint32_t end, Visit&& visit)
{
    static LogRecord page[16];
    for (bool fresh = true; order != end; order++, fresh = order % 16 == 0) {
        if (fresh && !log_flash_read(order / 16 * 16 % kLogSlots * sizeof(LogRecord), page, sizeof page)) return false;
        const LogRecord& r = page[order % 16];
        const bool good = !log_blank(r) && r.crc == log_crc(r) && r.order % kLogSlots == order % kLogSlots;
        visit(order, good ? &r : nullptr, r);
    }
    return true;
}

// The order of the oldest record that the ring can still hold. The sector of `next` has only new records.
static uint32_t log_oldest(void)
{
    const uint32_t sector = g_log.next / kLogPerSector * kLogPerSector;
    return sector > kLogSlots - kLogPerSector ? sector - (kLogSlots - kLogPerSector) : 0;
}

// Erase the sector where the next record goes. Its unread alerts are lost.
static bool log_clear_sector(void)
{
    const uint32_t slot = g_log.next % kLogSlots;
    const bool ok = log_scan(slot, slot + kLogPerSector, [](uint32_t, const LogRecord* r, const LogRecord&) {
        if (!r || r->kind != kLogAlert || r->number >= g_log.end) return;
        for (LogUnread& unread : g_log.unread) {
            if (r->number < unread.first) continue;
            unread.lost += r->number + 1 - unread.first;
            unread.first = r->number + 1;
        }
    });
    const uint32_t oldest = log_oldest();
    for (LogUnread& unread : g_log.unread) {
        if (unread.from < oldest) unread.from = oldest;
    }
    return ok && log_flash_erase(slot * sizeof(LogRecord));
}

static bool log_append(LogRecord& r)
{
    if (!g_log.ok) return false;
    r.order = g_log.next;
    r.reserved = 0;
    r.names = g_log.names;
    r.boot = g_log.boot;
    r.crc = log_crc(r);
    const bool ok = log_flash_write(g_log.next % kLogSlots * sizeof r, &r, sizeof r);
    g_log.next++;
    // Now, and not with the next alert: an erase takes long, and this alert is already safe.
    if (g_log.next % kLogPerSector == 0) g_log.ok = log_clear_sector();
    return ok;
}

// The reader has all alerts before `number`.
static void log_done(LogReader reader, uint32_t number)
{
    LogUnread& unread = g_log.unread[reader];
    if (number <= unread.first || number > g_log.end) return;
    LogRecord r = {};
    r.kind = kLogConfirm[reader];
    r.number = number;
    unread.first = number;
    if (number == g_log.end) unread.from = g_log.next;
    log_append(r);
}

// A new reader does not get the alerts from before this moment.
static void log_start_now(LogReader reader)
{
    log_done(reader, g_log.end);
    g_log.unread[reader].lost = 0;
}

// Find the end of the log and the unread alerts. `boot` is a new random number, `names` identifies the lists.
static bool log_mount(uint32_t boot, uint16_t names)
{
    g_log = {};
    g_log.names = names;
    g_log.boot = boot;
    bool any = false;
    uint32_t oldest = UINT32_MAX, foreign = 0;
    if (!log_scan(0, kLogSlots, [&](uint32_t, const LogRecord* r, const LogRecord&) {
            if (!r) return;
            if (!any || r->order >= g_log.next) g_log.next = r->order + 1;
            any = true;
            if (r->kind == kLogAlert) {
                if (r->number < oldest) oldest = r->number;
                if (r->number >= g_log.end) g_log.end = r->number + 1;
                if (r->names != names && r->number >= foreign) foreign = r->number + 1;
            }
            for (int i = 0; i < kReaders; i++) {
                if (r->kind != kLogConfirm[i]) continue;
                if (r->number > g_log.unread[i].first) g_log.unread[i].first = r->number;
                if (r->number > g_log.end) g_log.end = r->number;
            }
        })) return false;
    if (oldest > g_log.end) oldest = g_log.end;  // The log has no alerts.
    // A power cut can leave spoiled slots after the last good record.
    const uint32_t stop = (g_log.next + kLogPerSector - 1) / kLogPerSector * kLogPerSector;
    uint32_t free = stop;
    if (!log_scan(g_log.next, stop, [&](uint32_t order, const LogRecord*, const LogRecord& raw) {
            if (!log_blank(raw)) free = stop;
            else if (free == stop) free = order;
        })) return false;
    g_log.next = free;
    for (LogUnread& unread : g_log.unread) {
        if (oldest > unread.first) unread.first = oldest;
        unread.from = log_oldest();
    }
    // At the start of a sector, a power cut could have stopped its erase.
    g_log.ok = g_log.next % kLogPerSector != 0 || log_clear_sector();
    // Another detector with other sounds wrote these. Its bits have no meaning here.
    for (int i = 0; i < kReaders; i++) {
        LogUnread& unread = g_log.unread[i];
        if (foreign <= unread.first) continue;
        unread.lost += foreign - unread.first;
        log_done((LogReader)i, foreign);
    }
    return g_log.ok;
}

static bool log_alert(uint32_t seconds, uint32_t time, uint16_t sounds, uint16_t loud)
{
    LogRecord r = {};
    r.kind = kLogAlert;
    r.number = g_log.end;
    r.seconds = seconds;
    r.time = time;
    r.sounds = sounds;
    r.loud = loud;
    if (!log_append(r)) return false;
    g_log.end++;
    return true;
}

static bool log_clock(uint32_t seconds, uint32_t time)
{
    LogRecord r = {};
    r.kind = kLogClock;
    r.seconds = seconds;
    r.time = time;
    return log_append(r);
}

// Copy the oldest unread alerts. `*next` is the number to confirm with log_done when the reader has them.
// `numbers` gets the number of each alert. Together with `boot` of the alert, it identifies the alert.
static uint32_t log_read(LogReader reader, LogAlert* out, uint32_t max, uint32_t* next, uint32_t* numbers = nullptr)
{
    LogUnread& unread = g_log.unread[reader];
    uint32_t count = 0;
    *next = g_log.end;
    if (unread.first == g_log.end) return 0;
    log_scan(unread.from, g_log.next, [&](uint32_t order, const LogRecord* r, const LogRecord&) {
        if (!r) return;
        if (r->kind == kLogAlert && r->number >= unread.first && r->names == g_log.names) {
            if (!count) unread.from = order;
            if (count < max) {
                if (numbers) numbers[count] = r->number;
                out[count++] = {r->time, r->seconds, r->sounds, r->loud, r->boot};
            } else if (r->number < *next) {
                *next = r->number;
            }
        } else if (r->kind == kLogClock) {
            for (uint32_t i = 0; i < count; i++) {
                if (!out[i].time && out[i].boot == r->boot) out[i].time = r->time - (r->seconds - out[i].seconds);
            }
        }
    });
    return count;
}
