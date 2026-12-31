// The inner loops of rsed_net.c in portable C. The versions for a processor give the same results.
//
// A 16-bit pixel holds its channels in the order 0, 2, 1, 3, 4, 6, 5, 7, ... Two masks then turn four bytes into four
// 16-bit values. Weights are multiplied by 256 on the way, which leaves 8 more bits below each sum.
#pragma once
#include <assert.h>
#include <stdint.h>
#include <string.h>

#include "rsed_net_mac16.h"

// A layer that filters each channel alone takes its input as columns: all rows of one place, then the next place.
// Columns of 3 rows have 4 places and columns of 5 rows have 6, so that they start at a multiple of 4 bytes.
static inline int column_places(int k) { return k == 3 ? 4 : 6; }
static inline int filter_words(int k) { return k == 3 ? 6 : 16; }  // 32-bit words of one filter with 16-bit weights

typedef struct {
    int32_t mult, plus, minus;  // added to a product that is positive or negative
    int right;
} rsed_round_t;

static inline rsed_round_t round_of(int32_t mult, int right, int zero)
{
    const int32_t plus = 64 + (2 * zero + 1) * (1 << (right - 1));
    return (rsed_round_t){mult, plus, plus - 128, right};
}

// src/rsed/deployment/network.py explains why this equals the two roundings of TensorFlow Lite.
static inline uint8_t round_to_byte(int32_t sum, const rsed_round_t* q)
{
    const int32_t y = (int32_t)(((int64_t)sum * q->mult) >> 32);
    const int32_t v = (y + (y < 0 ? q->minus : q->plus)) >> q->right;
    return (uint8_t)((v < -128 ? -128 : v > 127 ? 127 : v) + 128);
}

static inline int wide_pixel(int channels) { return ((channels + 3) & ~3) * 2; }  // bytes of a 16-bit pixel

// Scratch of a layer that filters each channel alone
static inline int columns_bytes(int width, int pad, int k) { return ((width + 2 * pad + 1) * column_places(k) * 2 + 4 + 15) & ~15; }

static inline int slot16(int channel)  // place of a channel in a 16-bit pixel, in bytes
{
    static const uint8_t order[4] = {0, 4, 2, 6};
    return (channel & ~3) * 2 + order[channel & 3];
}

// A finished row with one channel after the other -> 16-bit pixels.
static void gather(const uint8_t* in, int pixels, int channels, uint8_t* out)
{
    const int wide = wide_pixel(channels);
    for (int c = 0; c < channels; c++) {
        uint8_t* to = out + slot16(c);
        for (int p = 0; p < pixels; p++, to += wide) *to = *in++;
    }
}

#if !RSED_NET_MAC16
// Pixels of `ic` bytes -> 16-bit pixels.
static void widen(const uint8_t* in, int pixels, int ic, uint8_t* out)
{
    const int wide = wide_pixel(ic);
    memset(out, 0, pixels * wide);
    for (; pixels > 0; pixels--, in += ic, out += wide) {
        for (int c = 0; c < ic; c++) out[slot16(c)] = in[c];
    }
}

// The same, and each channel is multiplied by its factor from a squeeze block.
static void widen_scaled(const uint8_t* in, int pixels, int ic, int zero, const uint8_t* factors, int factor_zero, const rsed_round_t* q, uint8_t* out)
{
    const int wide = wide_pixel(ic);
    memset(out, 0, pixels * wide);
    for (int c = 0; c < ic; c++) {
        const int32_t factor = (factors[c] - factor_zero) * 256;
        const uint8_t* from = in + c;
        uint8_t* to = out + slot16(c);
        for (int p = 0; p < pixels; p++, from += ic, to += wide) *to = round_to_byte((*from - zero) * factor, q);
    }
}

// A 1x1 convolution. params: for each output channel its bias and shift in one number, then its multiplier.
static void pointwise(const uint8_t* x16, int pixels, int ic, const int8_t* w, const int32_t* params, int oc, int zero, const uint8_t* lut,
                      uint8_t* out, int pixel_step, int channel_step, uint8_t* weights)
{
    (void)weights;
    const int wide = (ic + 3) & ~3;
    for (int c = 0; c < oc; c++, w += wide, params += 2) {
        const rsed_round_t q = round_of(params[1], params[0] & 31, zero);
        for (int p = 0; p < pixels; p++) {
            const uint8_t* x = x16 + p * wide * 2;
            int32_t sum = params[0] & ~255;
            for (int i = 0; i < wide; i++) {
                assert(!x[slot16(i) + 1]);
                sum += x[slot16(i)] * (w[i] * 256);
            }
            const uint8_t v = round_to_byte(sum, &q);
            out[c * channel_step + p * pixel_step] = lut ? lut[v] : v;
        }
    }
}

// One row of results. Channel c reads its rows at c * offset_step. A missing row is border. `w` holds the filters in the
// order of the columns. The results are 16-bit pixels when channel_step is 0.
static void deep_rows(const uint8_t* const* rows, int k, int channels, int offset_step, int width, int pad, int zero, const int16_t* w,
                      const int32_t* params, int zout, const uint8_t* lut, int stride, uint8_t* out, int out_step, int channel_step, int n, uint8_t* scratch)
{
    for (int i = 1; i < columns_bytes(width, pad, k); i += 2) assert(!scratch[i]);  // The loops for the MAC16 unit need these zeros.
    for (int c = 0; c < channels; c++, w += 2 * filter_words(k), params += 2) {
        const rsed_round_t q = round_of(params[1], params[0] & 31, zout);
        uint8_t* to = out + (channel_step ? c * channel_step : slot16(c));
        for (int i = 0, at = -pad; i < n; i++, at += stride, to += out_step) {
            int32_t sum = params[0] & ~255;
            for (int r = 0; r < k; r++) {
                for (int x = 0; x < k; x++) {
                    const int inside = rows[r] && at + x >= 0 && at + x < width;
                    sum += (inside ? rows[r][c * offset_step + at + x] : zero) * w[x * column_places(k) + r];
                }
            }
            const uint8_t v = round_to_byte(sum, &q);
            *to = lut ? lut[v] : v;
        }
    }
}

// A whole tensor. The result can be at the place of the input.
static void deep_whole(const uint8_t* in, int height, int width, int channels, int k, int pad, int stride, int zero, const int8_t* w,
                       const int32_t* params, int zout, const uint8_t* lut, uint8_t* out, int out_height, int out_width, uint8_t* scratch)
{
    const int wide = width + 2 * pad;
    memset(scratch, zero, (height + 2 * pad) * wide);
    for (int c = 0; c < channels; c++, w += k * k, params += 2) {
        const rsed_round_t q = round_of(params[1], params[0] & 31, zout);
        for (int y = 0; y < height; y++) {
            for (int x = 0; x < width; x++) scratch[(y + pad) * wide + pad + x] = in[(y * width + x) * channels + c];
        }
        uint8_t* to = out + c;
        for (int y = 0; y < out_height; y++) {
            for (int x = 0; x < out_width; x++, to += channels) {
                int32_t sum = params[0] & ~255;
                for (int i = 0; i < k * k; i++) sum += scratch[(y * stride + i / k) * wide + x * stride + i % k] * (w[i] * 256);
                const uint8_t v = round_to_byte(sum, &q);
                *to = lut ? lut[v] : v;
            }
        }
    }
}
#else
#include "rsed_net_glue.h"
#endif

// The sum of two finished rows -> 16-bit pixels
static void add_to_pixels(const uint8_t* a, const uint8_t* b, const int32_t* tables, int pixels, int channels, uint8_t* x16)
{
    const int wide = wide_pixel(channels);
    for (int c = 0; c < channels; c++) {
        uint8_t* to = x16 + slot16(c);
        for (int p = 0; p < pixels; p++, to += wide) {
            const int32_t v = (tables[*a++] + tables[256 + *b++]) >> 20;
            *to = (uint8_t)((v < -128 ? -128 : v > 127 ? 127 : v) + 128);
        }
    }
}

static void add_bytes(const uint8_t* a, const uint8_t* b, const int32_t* tables, int n, uint8_t* out)
{
    for (; n > 0; n--) {
        const int32_t v = (tables[*a++] + tables[256 + *b++]) >> 20;
        *out++ = (uint8_t)((v < -128 ? -128 : v > 127 ? 127 : v) + 128);
    }
}

static void add_up(const uint8_t* in, int pixels, int channels, int32_t* sums)
{
    memset(sums, 0, channels * sizeof(int32_t));
    int c = 0;
    for (; c + 4 <= channels; c += 4, sums += 4) {  // two sums in each word. 256 pixels fit in 16 bits
        const uint8_t* at = in + c;
        for (int left = pixels; left > 0; left -= 256) {
            uint32_t even = 0, odd = 0;
            for (int p = left < 256 ? left : 256; p > 0; p--, at += channels) {
                const uint32_t v = *(const uint32_t*)at;
                even += v & 0x00FF00FF;
                odd += v >> 8 & 0x00FF00FF;
            }
            sums[0] += even & 0xFFFF;
            sums[1] += odd & 0xFFFF;
            sums[2] += even >> 16;
            sums[3] += odd >> 16;
        }
    }
    for (; c < channels; c++) {
        const uint8_t* at = in + c;
        for (int p = 0; p < pixels; p++, at += channels) *sums += *at;
        sums++;
    }
}
