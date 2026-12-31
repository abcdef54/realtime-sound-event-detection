// The alert log of the board on a simulated flash that loses its power in the middle of a write or an erase.
// Usage: alert_log CUTS SEED. Prints the number of checks. An error stops the program.
#include <deque>
#include <random>
#include <stdio.h>
#include <stdlib.h>
#include <vector>

#define RSED_ALERT_LOG_BYTES (4 * 4096)  // small, so that the log goes around many times
#include "../firmware/main/alert_log.h"

struct PowerCut {};
static std::vector<uint8_t> g_flash(RSED_ALERT_LOG_BYTES);
static std::mt19937 g_random;
static long g_left = -1;  // bytes or erase steps until the power goes off, -1: never
static long g_checks;

#define CHECK(ok) do { g_checks++; if (!(ok)) { printf("line %d: %s\n", __LINE__, #ok); exit(1); } } while (0)

static void spend(void)
{
    if (g_left > 0) g_left--;
    if (g_left == 0) throw PowerCut();
}

static bool log_flash_read(uint32_t at, void* data, uint32_t bytes)
{
    CHECK(at + bytes <= g_flash.size());
    memcpy(data, &g_flash[at], bytes);
    return true;
}

static bool log_flash_write(uint32_t at, const void* data, uint32_t bytes)
{
    CHECK(at + bytes <= g_flash.size() && at % 32 == 0 && bytes == 32);
    for (uint32_t i = 0; i < bytes; i++) CHECK(g_flash[at + i] == 0xFF);  // Never write twice.
    for (uint32_t i = 0; i < bytes; i++) {
        const uint8_t byte = ((const uint8_t*)data)[i];
        g_flash[at + i] = byte | (uint8_t)g_random();  // The power can go off while some bits are still 1.
        spend();
        g_flash[at + i] = byte;
    }
    return true;
}

static bool log_flash_erase(uint32_t at)
{
    CHECK(at % 4096 == 0 && at < g_flash.size());
    for (int step = 0; step < 16; step++) {  // Bits turn to 1 in any order.
        for (uint32_t i = 0; i < 4096; i++) g_flash[at + i] |= (uint8_t)(g_random() & g_random());
        spend();
    }
    memset(&g_flash[at], 0xFF, 4096);
    return true;
}

struct Alert { uint32_t number, seconds, time; uint16_t sounds; uint32_t boot, order; };
static constexpr uint32_t kRow = 7;

typedef std::deque<Alert> Unread;

static void drop_before(Unread& unread, uint32_t number)
{
    while (!unread.empty() && unread.front().number < number) unread.pop_front();
}

// Take the alerts that new ones replaced from the list. Only the oldest sector of the log can go.
static uint32_t drop_lost(Unread& unread, uint32_t first)
{
    uint32_t gone = 0;
    for (; !unread.empty() && unread.front().number < first; gone++) {
        CHECK(unread.front().order + kLogSlots - kLogPerSector < g_log.next);
        unread.pop_front();
    }
    return gone;
}

// Each reader must get exactly its own alerts, page by page, without a change of the flash.
static void check_unread(const Unread (&unread)[kReaders])
{
    for (int reader = 0; reader < kReaders; reader++) {
        const Unread& expected = unread[reader];
        const uint32_t first = g_log.unread[reader].first;
        LogAlert rows[kRow];
        uint32_t next, numbers[kRow], count = log_read((LogReader)reader, rows, kRow, &next, numbers);
        CHECK(count == (expected.size() < kRow ? expected.size() : kRow) && g_log.end - first == expected.size());
        for (uint32_t i = 0; i < count; i++) {
            const Alert& e = expected[i];
            CHECK(rows[i].seconds == e.seconds && rows[i].time == e.time && rows[i].sounds == e.sounds);
            CHECK(rows[i].boot == e.boot && numbers[i] == e.number);
        }
        CHECK(next == (count < expected.size() ? expected[count].number : g_log.end) && g_log.unread[reader].first == first);
    }
}

// The record of one reader can outlive all alerts. The other reader must not wait for alerts that are gone.
static void check_log_without_alerts(LogReader reader)
{
    memset(g_flash.data(), 0xFF, g_flash.size());
    CHECK(log_mount(1, 0x1234) && log_alert(1, 0, 1, 0) && log_alert(2, 0, 1, 0));
    log_done(reader, 2);
    memset(g_flash.data(), 0xFF, 2 * sizeof(LogRecord));
    CHECK(log_mount(2, 0x1234) && g_log.end == 2);
    for (const LogUnread& unread : g_log.unread) CHECK(unread.first == 2);
}

int main(int, char** argv)
{
    const int cuts = atoi(argv[1]);
    g_random.seed(atoi(argv[2]));
    check_log_without_alerts(kReaderPc);
    check_log_without_alerts(kReaderServer);
    for (uint8_t& byte : g_flash) byte = g_random();  // The old firmware can leave anything here.
    Unread unread[kReaders];
    uint32_t boot = 0, lost[kReaders] = {};
    for (int cut = 0; cut <= cuts; cut++) {
        g_left = -1;
        // One start in four loses its power too.
        if (g_random() % 4 == 0) g_left = 1 + g_random() % 20;
        Alert pending = {};          // was being written when the power went off
        uint32_t done[kReaders] = {};  // was being confirmed
        bool clock_pending = false, clock = false;
        try {
            CHECK(log_mount(++boot, 0x1234));
            g_left = cut == cuts ? -1 : 1 + g_random() % (g_random() % 4 ? 800 : 12000);
            const uint32_t start = 1700000000 + boot * 1000;
            check_unread(unread);
            uint32_t counted[kReaders];
            for (int i = 0; i < kReaders; i++) counted[i] = g_log.unread[i].lost;
            // A reader loses only what it counts.
            const auto check_lost = [&] {
                for (int i = 0; i < kReaders; i++) {
                    const uint32_t gone = g_log.unread[i].lost - counted[i];
                    CHECK(drop_lost(unread[i], g_log.unread[i].first) == gone);
                    counted[i] += gone;
                    lost[i] += gone;
                }
            };
            for (uint32_t s = 1; s < 400; s++) {
                const uint32_t what = g_random() % 16;
                if (what < 11) {
                    pending = {g_log.end, s, clock ? start + s : 0, (uint16_t)g_random(), boot, g_log.next};
                    CHECK(log_alert(s, pending.time, pending.sounds, 0));
                    for (Unread& u : unread) u.push_back(pending);
                    pending = {};
                } else if (what < 13) {
                    // Each reader is away during some of the power-ons. It reads one page, or everything.
                    const LogReader reader = what == 11 ? kReaderPc : kReaderServer;
                    const int turn = cut / (reader == kReaderPc ? 1 : 4);
                    while (!unread[reader].empty() && turn % 3) {
                        LogAlert rows[kRow];
                        uint32_t next;
                        log_read(reader, rows, 1 + g_random() % kRow, &next);
                        done[reader] = next;
                        log_done(reader, next);
                        done[reader] = 0;
                        drop_before(unread[reader], next);
                        check_lost();
                        if (turn % 6 != 1) break;
                    }
                } else if (what == 13 && !clock) {
                    clock_pending = true;
                    CHECK(log_clock(s, start + s));
                    clock_pending = false;
                    clock = true;
                    for (Unread& u : unread) for (Alert& a : u) if (a.boot == boot) a.time = start + a.seconds;
                } else if (what == 14 && g_random() % 64 == 0) {
                    done[kReaderServer] = g_log.end;
                    log_start_now(kReaderServer);
                    CHECK(g_log.unread[kReaderServer].lost == 0);
                    done[kReaderServer] = counted[kReaderServer] = 0;
                    unread[kReaderServer].clear();
                }
                check_lost();
                if (s % 8 == 0) check_unread(unread);
            }
        } catch (PowerCut&) {
            // Look at the flash as the next start will see it. Every finished alert must be there. The interrupted step
            // may or may not have reached the flash.
            g_left = -1;
            const std::vector<uint8_t> image = g_flash;
            CHECK(log_mount(0, 0x1234));
            for (int i = 0; i < kReaders; i++) {
                Unread& u = unread[i];
                const uint32_t first = g_log.unread[i].first;
                if (pending.boot && g_log.end == pending.number + 1) u.push_back(pending);
                if (done[i] && first >= done[i]) drop_before(u, done[i]);
                // The next sector is erased when it is needed. That may remove at most one sector of the oldest alerts.
                CHECK(drop_lost(u, first) <= kLogPerSector);
            }
            if (clock_pending) {  // All alerts of this power-on have a time, or none has.
                for (int i = 0; i < kReaders; i++) {
                    Unread& u = unread[i];
                    std::vector<LogAlert> rows(u.size() + 1);
                    uint32_t next;
                    log_read((LogReader)i, rows.data(), rows.size(), &next);
                    const bool dated = !u.empty() && u.back().boot == boot && rows[u.size() - 1].time;
                    for (Alert& a : u) if (dated && a.boot == boot) a.time = 1700000000 + boot * 1000 + a.seconds;
                }
            }
            check_unread(unread);
            g_flash = image;  // The real start may lose its power again.
        }
    }
    // Another detector must not read these alerts with its own list of sounds.
    const AlertLog last = g_log;
    CHECK(log_mount(++boot, 0x4321));
    for (int i = 0; i < kReaders; i++) {
        CHECK(g_log.unread[i].first == g_log.end && g_log.unread[i].lost == last.end - last.unread[i].first);
    }
    printf("%d power cuts, %u alerts, replaced by newer ones: %u for the PC and %u for the server, %ld checks\n", cuts,
           g_log.end, lost[kReaderPc], lost[kReaderServer], g_checks);
}
