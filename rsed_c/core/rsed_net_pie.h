// The choice of the layout of network.py for the chip, and the interface of rsed_net_pie.S.
#pragma once
#ifdef ESP_PLATFORM
#include "sdkconfig.h"
#if CONFIG_IDF_TARGET_ESP32S3 && !defined(RSED_NET_WORDS)
#define RSED_NET_VECTOR 1
#define RSED_NET_PIE 1
#endif
#endif

#if RSED_NET_PIE && !defined(__ASSEMBLER__)
#include <stddef.h>
#include <stdint.h>

// The offsets of the fields are written as numbers in rsed_net_pie.S.
typedef struct {
    const int8_t* x;
    const int8_t* w;
    const void* params;
    int8_t* out;
    int32_t step, w_bytes, loops, n, channels;  // loops: the vectors of one pixel, divided by 2
    const int8_t* lut;
    const void* code;
} rsed_pie_points_t;
_Static_assert(offsetof(rsed_pie_points_t, code) == 40, "rsed_net_pie.S uses these offsets");

typedef struct {
    const int8_t* rows[3];
    int32_t steps[3], places, windows;  // places: 16 at once
    int8_t *out, *columns;
} rsed_pie_windows_t;
_Static_assert(offsetof(rsed_pie_windows_t, columns) == 36, "rsed_net_pie.S uses these offsets");

extern const void* const rsed_pie_points_code[3][8];
extern const void* const rsed_pie_bytes_code[3][2];
void rsed_pie_points(rsed_pie_points_t* d);
void rsed_pie_deep3(const int8_t* x, const int8_t* w, int column, int step, int n, uint8_t* sums);
void rsed_pie_deep5(const int8_t* x, const int8_t* w, int column, int step, int n, uint8_t* sums);
void rsed_pie_bytes(const uint8_t* sums, const void* params, int8_t* out, int step, int n, const void* code, const int8_t* lut);
void rsed_pie_spread(const int8_t* in, int step, int n, int8_t* out, int to_step, int again);
void rsed_pie_fill(int8_t* out, uint32_t word, int vectors);
void rsed_pie_sum(const int8_t* in, int step, int n, uint8_t* sums);
void rsed_pie_add(const int8_t* a, const int8_t* b, const int16_t* v, int vectors, int8_t* out);
void rsed_pie_scale(const int8_t* in, int groups, int pixels, const int16_t* split, const int16_t* head, int8_t* out);
void rsed_pie_windows(const rsed_pie_windows_t* d);
#endif
