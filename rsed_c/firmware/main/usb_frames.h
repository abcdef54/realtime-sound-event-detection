#pragma once
#include "driver/usb_serial_jtag.h"
#include "freertos/FreeRTOS.h"

// A PC can disappear in the middle of a frame. After `g_usb_wait` without progress the rest of the frame is skipped.
static TickType_t g_usb_wait = portMAX_DELAY;
static bool g_usb_lost;
static void (*g_usb_progress)(void);  // called after each part of a frame, when set

static void read_exact(void* buf, size_t n)
{
    uint8_t* p = (uint8_t*)buf;
    while (n && !g_usb_lost) {
        int r = usb_serial_jtag_read_bytes(p, n > 4096 ? 4096 : n, g_usb_wait);
        if (r > 0) {
            p += r;
            n -= r;
            if (g_usb_progress) g_usb_progress();
        } else {
            g_usb_lost = true;
        }
    }
}

static void write_exact(const void* buf, size_t n)
{
    const uint8_t* p = (const uint8_t*)buf;
    while (n && !g_usb_lost) {
        int w = usb_serial_jtag_write_bytes(p, n > 4096 ? 4096 : n, g_usb_wait);
        if (w > 0) {
            p += w;
            n -= w;
            if (g_usb_progress) g_usb_progress();
        } else {
            g_usb_lost = true;
        }
    }
}

static void write_u32(uint32_t v)
{
    write_exact(&v, 4);
}

static uint32_t read_u32(void)
{
    uint32_t v = 0;
    read_exact(&v, 4);
    return v;
}

// Returns false when no request starts within `wait`. A started magic word continues on the next call.
static bool wait_magic(TickType_t wait = portMAX_DELAY)
{
    const char* m = "RSRQ";
    static int got;
    while (got < 4) {
        uint8_t c;
        if (usb_serial_jtag_read_bytes(&c, 1, wait) != 1) return false;
        got = (c == (uint8_t)m[got]) ? got + 1 : (c == (uint8_t)m[0] ? 1 : 0);
    }
    got = 0;
    g_usb_lost = false;
    return true;
}
