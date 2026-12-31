// The analysis in internal RAM: rsed_stream.h with the network file that rsed_c/host/gen_net.py makes from the model.
#pragma once
#include "esp_rom_crc.h"
#include "rsed_stream.h"

extern const uint8_t kNetwork[] asm("_binary_network_net_start"), kNetworkEnd[] asm("_binary_network_net_end");

static const char* const kModelName = "features_int8";
static constexpr uint32_t kTakeBlocks = 1;

static rsed_stream_t g_analysis;
static uint32_t g_spent;  // time in us since the last window

static void engine_reset(void)
{
    rsed_stream_reset(&g_analysis);
    g_spent = g_analysis.mel_time = 0;
}

static size_t engine_used(void) { return rsed_net_rows_bytes(kNetwork) + rsed_net_arena_bytes(kNetwork); }
static size_t engine_reserved(void) { return engine_used(); }
static const int8_t* engine_output(int k) { return rsed_net_output(&g_analysis.net, k, nullptr); }

// The next 10 ms of the stream. Returns true when they complete a window. Read its features before the next call.
static bool engine_block(const int16_t* pcm)
{
    const int64_t start = esp_timer_get_time();
    const bool window = rsed_stream_block(&g_analysis, pcm);
    g_spent += (uint32_t)(esp_timer_get_time() - start);
    if (!window) return false;
    const int8_t* outputs[RSED_MAX_SEGMENTS] = {};
    for (int k = 0; k < g_analysis.net.file->outputs && k < RSED_MAX_SEGMENTS; k++) outputs[k] = engine_output(k);
    decide(outputs, g_analysis.mel_time, g_spent - g_analysis.mel_time);
    g_spent = g_analysis.mel_time = 0;
    return true;
}

static bool engine_take(uint32_t next) { return engine_block(g_ring + next % kRingBlocks * kBlock); }

// The network file names its model by the SHA-256, and its own CRC-32 shows a damaged flash.
static void model_check(void)
{
    const rsed_net_file_t* f = (const rsed_net_file_t*)kNetwork;
    for (int i = 0; i < 32; i++) snprintf(g_model_sha + 2 * i, 3, "%02x", f->model_sha256[i]);
    const uint32_t length = kNetworkEnd - kNetwork;
    g_model_ok = strcmp(g_model_sha, kCfg->feature_model_sha256) == 0 && (uint32_t)f->bytes <= length &&
                 esp_rom_crc32_le(0, kNetwork + sizeof *f, f->bytes - sizeof *f) == f->crc;
}

static uint32_t clock_us(void) { return (uint32_t)esp_timer_get_time(); }

static bool engine_open(void)
{
    model_check();
    const uint32_t caps = MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT;
    uint8_t* arena = (uint8_t*)heap_caps_aligned_alloc(16, rsed_net_arena_bytes(kNetwork), caps);
    uint8_t* rows = (uint8_t*)heap_caps_aligned_alloc(16, rsed_net_rows_bytes(kNetwork), caps);
    if (!arena || !rows || !g_model_ok || !rsed_stream_open(&g_analysis, kNetwork, rows, arena)) return false;
    g_analysis.clock = clock_us;
    return true;
}

static void engine_use_cores(void) {}
static int engine_cores(void) { return 1; }
