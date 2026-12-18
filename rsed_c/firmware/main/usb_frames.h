#pragma once
#include "driver/usb_serial_jtag.h"
#include "freertos/FreeRTOS.h"

static void read_exact(void* buf, size_t n)
{
    uint8_t* p = (uint8_t*)buf;
    while (n) {
        int r = usb_serial_jtag_read_bytes(p, n > 4096 ? 4096 : n, portMAX_DELAY);
        if (r > 0) {
            p += r;
            n -= r;
        }
    }
}

static void write_exact(const void* buf, size_t n)
{
    const uint8_t* p = (const uint8_t*)buf;
    while (n) {
        int w = usb_serial_jtag_write_bytes(p, n > 4096 ? 4096 : n, portMAX_DELAY);
        if (w > 0) {
            p += w;
            n -= w;
        }
    }
}

static void write_u32(uint32_t v)
{
    write_exact(&v, 4);
}

static uint32_t read_u32(void)
{
    uint32_t v;
    read_exact(&v, 4);
    return v;
}

static void wait_magic(void)
{
    const char* m = "RSRQ";
    int got = 0;
    while (got < 4) {
        uint8_t c;
        read_exact(&c, 1);
        got = (c == (uint8_t)m[got]) ? got + 1 : (c == (uint8_t)m[0] ? 1 : 0);
    }
}
