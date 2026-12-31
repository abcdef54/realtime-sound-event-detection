// The inner loops of rsed_net.c in portable C. The versions for a processor give the same results.
//
// A 16-bit pixel holds its channels in the order 0, 2, 1, 3, 4, 6, 5, 7, ... Two masks then turn four bytes into four
// 16-bit values. Weights are multiplied by 256 on the way, which leaves 8 more bits below each sum.
#pragma once
#include <stdint.h>
#include <string.h>

typedef struct {
    int32_t mult, plus, minus;  // added to a product that is positive or negative
    int right;
} rsed_round_t;

static inline rsed_round_t round_of(int32_t mult, int right, int zero)
{
    const int32_t plus = 64 + (2 * zero + 1) * (1 << (right - 1));
    return (rsed_round_t){mult, plus, plus - 128, right};
}

// rsed_c/host/gen_net.py explains why this equals the two roundings of TensorFlow Lite.
static inline uint8_t round_to_byte(int32_t sum, const rsed_round_t* q)
{
    const int32_t y = (int32_t)(((int64_t)sum * q->mult) >> 32);
    const int32_t v = (y + (y < 0 ? q->minus : q->plus)) >> q->right;
    return (uint8_t)((v < -128 ? -128 : v > 127 ? 127 : v) + 128);
}

static inline int slot16(int channel)  // place of a channel in a 16-bit pixel, in bytes
{
    static const uint8_t order[4] = {0, 4, 2, 6};
    return (channel & ~3) * 2 + order[channel & 3];
}

// Pixels of `ic` bytes -> 16-bit pixels.
static void widen(const uint8_t* in, int pixels, int ic, uint8_t* out)
{
    const int wide = ((ic + 3) & ~3) * 2;
    memset(out, 0, pixels * wide);
    for (; pixels > 0; pixels--, in += ic, out += wide) {
        for (int c = 0; c < ic; c++) out[slot16(c)] = in[c];
    }
}

// The same, and each channel is multiplied by its factor from a squeeze block.
static void widen_scaled(const uint8_t* in, int pixels, int ic, int zero, const uint8_t* factors, int factor_zero, const rsed_round_t* q, uint8_t* out)
{
    const int wide = ((ic + 3) & ~3) * 2;
    memset(out, 0, pixels * wide);
    for (int c = 0; c < ic; c++) {
        const int32_t factor = (factors[c] - factor_zero) * 256;
        const uint8_t* from = in + c;
        uint8_t* to = out + slot16(c);
        for (int p = 0; p < pixels; p++, from += ic, to += wide) *to = round_to_byte((*from - zero) * factor, q);
    }
}

// A finished row with one channel after the other -> 16-bit pixels.
static void gather(const uint8_t* in, int pixels, int channels, uint8_t* out)
{
    const int wide = ((channels + 3) & ~3) * 2;
    for (int c = 0; c < channels; c++) {
        uint8_t* to = out + slot16(c);
        for (int p = 0; p < pixels; p++, to += wide) *to = *in++;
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
            for (int i = 0; i < wide; i++) sum += x[slot16(i)] * (w[i] * 256);
            const uint8_t v = round_to_byte(sum, &q);
            out[c * channel_step + p * pixel_step] = lut ? lut[v] : v;
        }
    }
}

// One channel of `k` rows with its border -> 16-bit values. A missing row is border.
static void take_plane(const uint8_t* const* rows, int k, int offset, int step, int width, int pad, int zero, int16_t* plane, int plane_width)
{
    for (int r = 0; r < k; r++, plane += plane_width) {
        for (int x = 0; x < plane_width; x++) plane[x] = (int16_t)zero;
        const uint8_t* in = rows[r];
        if (!in) continue;
        in += offset;
        for (int x = 0; x < width; x++, in += step) plane[pad + x] = *in;
    }
}

// One output row of one filter of 3x3 or 5x5 weights.
static void filter_row(const int16_t* plane, int plane_width, int k, int stride, const int8_t* w, const int32_t* params, int zero, const uint8_t* lut,
                       uint8_t* out, int out_step, int n)
{
    const rsed_round_t q = round_of(params[1], params[0] & 31, zero);
    for (; n > 0; n--, plane += stride, out += out_step) {
        int32_t sum = params[0] & ~255;
        for (int r = 0; r < k; r++) {
            for (int x = 0; x < k; x++) sum += plane[r * plane_width + x] * (w[r * k + x] * 256);
        }
        const uint8_t v = round_to_byte(sum, &q);
        *out = lut ? lut[v] : v;
    }
}

// The sum of two finished rows -> 16-bit pixels
static void add_rows(const uint8_t* a, const uint8_t* b, const int32_t* tables, int pixels, int channels, uint8_t* x16)
{
    const int wide = ((channels + 3) & ~3) * 2;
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
    for (; pixels > 0; pixels--) {
        for (int c = 0; c < channels; c++) sums[c] += *in++;
    }
}
