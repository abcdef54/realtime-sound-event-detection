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

struct Alert { uint32_t number, seconds, time; uint16_t sounds; uint32_t boot; };
static constexpr uint32_t kRow = 7;

// The log must return exactly these alerts, page by page, without a change of the flash.
static void check_unread(const std::deque<Alert>& expected)
{
    const uint32_t first = g_log.first;
    LogAlert rows[kRow];
    uint32_t next, count = log_read(rows, kRow, &next);
    CHECK(count == (expected.size() < kRow ? expected.size() : kRow) && g_log.end - first == expected.size());
    for (uint32_t i = 0; i < count; i++) {
        const Alert& e = expected[i];
        CHECK(rows[i].seconds == e.seconds && rows[i].time == e.time && rows[i].sounds == e.sounds && rows[i].boot == e.boot);
    }
    CHECK(next == (count < expected.size() ? expected[count].number : g_log.end) && g_log.first == first);
}

int main(int, char** argv)
{
    const int cuts = atoi(argv[1]);
    g_random.seed(atoi(argv[2]));
    for (uint8_t& byte : g_flash) byte = g_random();  // The old firmware can leave anything here.
    std::deque<Alert> unread;
    uint32_t boot = 0, lost = 0;
    for (int cut = 0; cut <= cuts; cut++) {
        g_left = -1;
        // One start in four loses its power too.
        if (g_random() % 4 == 0) g_left = 1 + g_random() % 20;
        Alert pending = {};     // was being written when the power went off
        uint32_t done = 0;      // was being confirmed
        bool clock_pending = false, clock = false;
        try {
            CHECK(log_mount(++boot, 0x1234));
            g_left = cut == cuts ? -1 : 1 + g_random() % (g_random() % 4 ? 800 : 12000);
            const uint32_t start = 1700000000 + boot * 1000;
            check_unread(unread);
            for (uint32_t s = 1; s < 400; s++) {
                const uint32_t what = g_random() % 16;
                if (what < 12) {
                    pending = {g_log.end, s, clock ? start + s : 0, (uint16_t)g_random(), boot};
                    const uint32_t before = g_log.lost;
                    CHECK(log_alert(s, pending.time, pending.sounds, 0));
                    unread.push_back(pending);
                    pending = {};
                    lost += g_log.lost - before;
                } else if (what < 13 && !unread.empty() && cut % 3) {
                    const bool all = cut % 6 == 1;  // the PC reads one page, or everything
                    do {
                        LogAlert rows[kRow];
                        uint32_t next;
                        log_read(rows, kRow, &next);
                        done = next;
                        log_done(next);
                        done = 0;
                        while (!unread.empty() && unread.front().number < next) unread.pop_front();
                    } while (all && !unread.empty());
                } else if (what == 13 && !clock) {
                    clock_pending = true;
                    CHECK(log_clock(s, start + s));
                    clock_pending = false;
                    clock = true;
                    for (Alert& a : unread) if (a.boot == boot) a.time = start + a.seconds;
                }
                while (!unread.empty() && unread.front().number < g_log.first) unread.pop_front();
                if (s % 8 == 0) check_unread(unread);
            }
        } catch (PowerCut&) {
            // Look at the flash as the next start will see it. Every finished alert must be there. The interrupted step
            // may or may not have reached the flash.
            g_left = -1;
            const std::vector<uint8_t> image = g_flash;
            const AlertLog before = g_log;
            CHECK(log_mount(0, 0x1234));
            if (pending.boot && g_log.end == pending.number + 1) unread.push_back(pending);
            if (done && g_log.first >= done) while (!unread.empty() && unread.front().number < done) unread.pop_front();
            // The next sector is erased when it is needed. That may remove at most one sector of the oldest alerts.
            uint32_t gone = 0;
            while (!unread.empty() && unread.front().number < g_log.first) unread.pop_front(), gone++;
            CHECK(gone <= kLogPerSector);
            if (gone) CHECK(before.end - before.first > kLogSlots / 4);
            if (clock_pending) {  // All alerts of this power-on have a time, or none has.
                std::vector<LogAlert> rows(unread.size() + 1);
                uint32_t next;
                log_read(rows.data(), rows.size(), &next);
                const bool dated = !unread.empty() && unread.back().boot == boot && rows[unread.size() - 1].time;
                for (Alert& a : unread) if (dated && a.boot == boot) a.time = 1700000000 + boot * 1000 + a.seconds;
            }
            check_unread(unread);
            g_flash = image;  // The real start may lose its power again.
        }
    }
    // Another detector must not read these alerts with its own list of sounds.
    const uint32_t left = g_log.end - g_log.first;
    CHECK(log_mount(++boot, 0x4321) && g_log.first == g_log.end && g_log.lost == left);
    printf("%d power cuts, %u alerts, %u replaced by newer ones, %ld checks\n", cuts, g_log.end, lost, g_checks);
}
