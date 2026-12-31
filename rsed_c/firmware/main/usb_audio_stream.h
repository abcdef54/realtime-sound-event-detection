// The commands that carry audio, for the analysis in internal RAM. The PC sends small pieces, and it keeps the last two
// seconds itself. INFO tells it the size of a piece.
#pragma once

static constexpr uint32_t kPieceBlocks = 5;
static_assert(kHopBlocks % kPieceBlocks == 0 && kPieceBlocks * kBlock * sizeof(int16_t) <= kUsbBytes, "A window ends with a piece");

// Flag 1: the audio starts again two seconds before the end of the next window. The decisions continue.
static void on_audio(uint32_t n, uint32_t flags)
{
    if (n == 0 || n > kPieceBlocks * kBlock || n % kBlock) {  // protocol error: report no window
        drain(n * sizeof(int16_t));
        write_exact("RSDT", 4);
        write_u32(0);
        return;
    }
    read_exact(g_usb_data, n * sizeof(int16_t));
    if (g_usb_lost) return;
    bool window = false;
    size_t len = 0;
    on_analysis([&] {
        usb_takes_stream();
        if (flags & 1) engine_reset();
        for (uint32_t at = 0; at < n; at += kBlock) window = engine_block((const int16_t*)g_usb_data + at);
        len = window ? pack_window(g_usb_data) : 0;
    });
    write_exact("RSDT", 4);
    write_u32(window);
    write_exact(g_usb_data, len);
}

// Frame `t` of a clip of at most four blocks, as model input. The PC asks for each frame of a window.
static void on_mel(uint32_t n, uint32_t t)
{
    if (n < 2 * kBlock || n > 4 * kBlock || t > 3) {
        drain(n * sizeof(int16_t));
        write_exact("RSIN", 4);
        write_u32(0);
        return;
    }
    read_exact(g_usb_data, n * sizeof(int16_t));
    if (g_usb_lost) return;
    uint8_t frame[128];
    on_analysis([&] {
        usb_takes_stream();
        rsed_spectrum_frame(&g_analysis.spectrum, (const int16_t*)g_usb_data, n, t, frame);
    });
    for (uint8_t& v : frame) v ^= 128;
    write_exact("RSIN", 4);
    write_u32(sizeof frame);
    write_exact(frame, sizeof frame);
}

// Frames `t`, `t + 1`, ... of a model input, 128 bytes each. The features follow the last frame of the window.
static void on_model(uint32_t n, uint32_t t)
{
    const uint32_t frames = n / 128;
    if (n == 0 || n % 128 || n > kUsbBytes || t + frames > RSED_STREAM_WINDOW || (t == 0 && frames < 2)) {
        drain(n);
        write_exact("RSMO", 4);
        write_u32(0);
        return;
    }
    read_exact(g_usb_data, n);
    if (g_usb_lost) return;
    size_t len = 0;
    on_analysis([&] {
        usb_takes_stream();
        for (uint32_t i = 0; i < n; i++) g_usb_data[i] ^= 128;
        rsed_net_t* net = &g_analysis.net;
        if (t == 0) engine_reset();
        for (uint32_t i = 0; i < frames; i++) {
            const uint8_t* frame = g_usb_data + 128 * i;
            if (t + i == RSED_STREAM_WINDOW - 1) {
                rsed_net_finish(net, frame);
                len = copy_features(g_usb_data);
                engine_reset();
                break;
            }
            rsed_net_frame(net, frame);
            if (t + i != 1) continue;
            rsed_net_start(net);
            rsed_net_edge(net, frame - 128);
            rsed_net_edge(net, frame);
        }
    });
    write_exact("RSMO", 4);
    write_u32(len);
    write_exact(g_usb_data, len);
}
