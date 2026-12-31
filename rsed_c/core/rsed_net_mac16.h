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

typedef struct {
    const uint8_t* x;        // 16-bit pixels, aligned to 4 bytes
    const int16_t* weights;  // 4 x groups, aligned to 4 bytes
    uint8_t* out;
    int32_t out_step, n, start, mult, plus, minus;
    const uint8_t* lut;      // entry 128 of the table
    int32_t groups;
    int32_t x_step;          // 0: the pixels follow each other. Else the distance from the last word of one to the next, in bytes
    int32_t right;
    const void* code;
} rsed_dots_t;

extern const void* const rsed_mac16_code[3][9];
extern const void* const rsed_mac16_slide_code[3][3];
void rsed_mac16_dots(const rsed_dots_t* d);
void rsed_mac16_widen(const uint8_t* in, int words, uint8_t* out);
void rsed_mac16_weights(const int8_t* in, int words, int16_t* out);
void rsed_mac16_copy(const uint8_t* in, int in_step, int n, uint8_t* out, int out_step);
void rsed_mac16_columns3(const uint8_t* const rows[3], int offset, int n, uint8_t* out);
void rsed_mac16_columns5(const uint8_t* const rows[5], int offset, int n, uint8_t* out);
#endif
