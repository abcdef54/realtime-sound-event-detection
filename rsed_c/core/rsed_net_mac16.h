// Interface of rsed_net_mac16.S, and the choice of the inner loops for the chip.
#pragma once
#ifdef ESP_PLATFORM
#include "sdkconfig.h"
#if CONFIG_IDF_TARGET_ESP32 || CONFIG_IDF_TARGET_ESP32S3
#define RSED_NET_MAC16 1
#endif
#endif

#if RSED_NET_MAC16 && !defined(__ASSEMBLER__)
#include <stdint.h>

// The offsets of the fields are written as numbers in rsed_net_mac16.S.
typedef struct {
    const uint8_t* x;       // 4 bytes before the 16-bit pixels, which start at a multiple of 4 bytes
    const int8_t* w;
    const int32_t* params;
    uint8_t* out;
    int32_t pixel_step, channel_step, n, groups, channels;
    int16_t* weights;       // 4 bytes before the room for the weights of one channel
    int32_t zero2;          // 2 x zero point + 1
    const uint8_t* lut;     // entry 128 of the table
    const void* code;
} rsed_points_t;

typedef struct {
    const uint8_t* in;
    int32_t in_step, width, height;
    uint8_t* out;
    int32_t out_step, n, rows;
    const uint8_t* columns;  // 4 bytes before the first column
    const uint8_t* turned;   // 4 bytes before the filter for the next row
    int32_t turns_bytes, turn_step;
    const uint8_t* turns_end;
    uint8_t *place, *place_end;  // of the next row in the first column behind the border
    int32_t places2, column, feed, stride, x_step, start, mult, zero2;
    const uint8_t* lut;
    int32_t zero;
    const void* code;
} rsed_deep_t;

extern const void* const rsed_mac16_points_code[3][13];
extern const void* const rsed_mac16_deep_code[3][2];
void rsed_mac16_points(rsed_points_t* d);
void rsed_mac16_deep(rsed_deep_t* d);
void rsed_mac16_scale(const uint8_t* in, int in_step, int n, uint8_t* out, int out_step, const int32_t* round);
void rsed_mac16_widen(const uint8_t* in, int words, uint8_t* out);
void rsed_mac16_copy(const uint8_t* in, int in_step, int n, uint8_t* out, int out_step);
void rsed_mac16_columns3(const uint8_t* const rows[3], int offset, int n, uint8_t* out);
void rsed_mac16_columns5(const uint8_t* const rows[5], int offset, int n, uint8_t* out);
#endif
