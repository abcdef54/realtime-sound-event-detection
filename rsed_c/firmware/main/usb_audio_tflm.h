// The commands that carry audio, for the analysis with TensorFlow Lite Micro. They hold a whole window at once.
#pragma once

static void on_mel(uint32_t n, uint32_t)
{
    int16_t* win = (int16_t*)g_usb_data;
    if (n != (uint32_t)kWin) {
        drain(n * sizeof(int16_t));
        write_exact("RSIN", 4);
        write_u32(0);
        return;
    }
    read_exact(win, kWin * sizeof(int16_t));
    if (g_usb_lost) return;
    TfLiteTensor* in = g_it->input(0);
    on_analysis([&] {
        usb_takes_stream();
        rsed_mel_compute(win, kWin, g_mel);
        g_mel_valid = false;
        quantise_mel(in->data.int8);
        memcpy(g_usb_data, in->data.int8, in->bytes);
    });
    write_exact("RSIN", 4);
    write_u32((uint32_t)in->bytes);
    write_exact(g_usb_data, in->bytes);
}

static void on_model(uint32_t n, uint32_t)
{
    TfLiteTensor* in = g_it->input(0);
    if (n != in->bytes) {  // protocol error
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
        memcpy(in->data.int8, g_usb_data, n);
        g_it->Invoke();
        g_mel_valid = false;  // the input no longer belongs to the stream
        len = copy_features(g_usb_data);
    });
    write_exact("RSMO", 4);
    write_u32(len);
    write_exact(g_usb_data, len);
}

static void on_audio(uint32_t n, uint32_t)
{
    if (n == 0 || n > (uint32_t)kHop) {  // protocol error: report no window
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
        window = feed((const int16_t*)g_usb_data, n);
        len = window ? pack_window(g_usb_data) : 0;
    });
    write_exact("RSDT", 4);
    write_u32(window);
    write_exact(g_usb_data, len);
}
