// The inner loops of rsed_net.c for the vector layout of network.py, in portable C. rsed_net_pie.S has the versions for
// the ESP32-S3, with the same results.
//
// A value is the INT8 value. Each pixel takes a multiple of 16 bytes, so one vector holds 16 channels.
#pragma once
#include <stdint.h>
#include <string.h>

#include "rsed_net_pie.h"

typedef struct {
    int32_t start, mult, plus, right;
} rsed_channel_t;

static inline int pitch(int channels) { return channels == 1 ? 1 : (channels + 15) & ~15; }  // bytes from one pixel to the next

static inline int8_t clamp8(int32_t v) { return (int8_t)(v < -128 ? -128 : v > 127 ? 127 : v); }

// network.py explains why this equals the two roundings of TensorFlow Lite.
static inline int8_t round_sum(int32_t sum, const rsed_channel_t* c)
{
    const int32_t y = (int32_t)(((int64_t)(sum * 8 + c->start) * c->mult) >> 32);
    return clamp8((y + (y < 0 ? c->plus - 4 : c->plus)) >> c->right);
}

#if !RSED_NET_PIE
// A 1x1 convolution. `lut` is the entry of the table for the value 0.
static void points(const int8_t* x, int pixels, int ic, const int8_t* w, const rsed_channel_t* params, int oc, int zout, const int8_t* lut, int8_t* out, int step)
{
    (void)zout;
    for (int c = 0; c < oc; c++, w += ic, params++) {
        for (int p = 0; p < pixels; p++) {
            int32_t sum = 0;
            for (int i = 0; i < ic; i++) sum += x[p * ic + i] * w[i];
            const int8_t v = round_sum(sum, params);
            out[p * step + c] = lut ? lut[v] : v;
        }
    }
}

// Sums of 16 channels that are filtered alone. x: k places with k rows each. The places are `column` bytes apart, the windows
// `step` bytes. Each window needs 64 bytes for its sums.
static void deep_sums(const int8_t* x, const int8_t* w, int k, int column, int step, int n, uint8_t* sums)
{
    for (int32_t* to = (int32_t*)sums; n > 0; n--, x += step, to += 16) {
        for (int c = 0; c < 16; c++) {
            to[c] = 0;
            for (int i = 0; i < k * k; i++) to[c] += x[i / k * column + i % k * 16 + c] * w[i * 16 + c];
        }
    }
}

static void deep_bytes(const uint8_t* sums, int n, const rsed_channel_t* params, int channels, int zout, const int8_t* lut, int8_t* out, int step)
{
    (void)zout;
    for (int c = 0; c < channels; c++, params++) {
        for (int p = 0; p < n; p++) {
            const int8_t v = round_sum(((const int32_t*)sums)[16 * p + c], params);
            out[p * step + c] = lut ? lut[v] : v;
        }
    }
}

// Copy n vectors to every to_step-th byte, and a second time `again` bytes later.
static void spread(const int8_t* in, int step, int n, int8_t* out, int to_step, int again)
{
    for (; n > 0; n--, in += step, out += to_step) {
        memcpy(out, in, 16);
        memcpy(out + again, in, 16);
    }
}

static void fill(int8_t* out, int value, int bytes) { memset(out, value, bytes); }

// The sum of all pixels for each channel
static void add_up(const int8_t* in, int pixels, int channels, int32_t* sums)
{
    memset(sums, 0, channels * sizeof(int32_t));
    for (int p = 0; p < pixels; p++, in += pitch(channels)) {
        for (int c = 0; c < channels; c++) sums[c] += in[c];
    }
}
#else
static inline int mode_of(int zout, const int8_t* lut) { return lut ? 2 : zout == -128 ? 0 : 1; }

static void points(const int8_t* x, int pixels, int ic, const int8_t* w, const rsed_channel_t* params, int oc, int zout, const int8_t* lut, int8_t* out, int step)
{
    const int groups = ic / 16;
    rsed_pie_points_t d = {x, w, params, out, step, ic, groups / 2, pixels, oc, lut, rsed_pie_points_code[mode_of(zout, lut)][groups <= 6 ? groups - 1 : 6 + (groups & 1)]};
    rsed_pie_points(&d);
}

static void deep_sums(const int8_t* x, const int8_t* w, int k, int column, int step, int n, uint8_t* sums)
{
    (k == 3 ? rsed_pie_deep3 : rsed_pie_deep5)(x, w, column, step, n, sums);
}

// Four sums of 20 bits take 10 bytes. rsed_pie_deep3 leaves a gap after eight of them.
static inline const uint8_t* place_of_sum(const uint8_t* sums, int c) { return sums + (c & 8) * 4 + (c & 6) / 2 * 5 + (c & 1); }

static void deep_bytes(const uint8_t* sums, int n, const rsed_channel_t* params, int channels, int zout, const int8_t* lut, int8_t* out, int step)
{
    const void* const* code = rsed_pie_bytes_code[mode_of(zout, lut)];
    for (int c = 0; c < channels; c++) rsed_pie_bytes(place_of_sum(sums, c), params + c, out + c, step, n, code[c & 1], lut);
}

#define spread rsed_pie_spread

static void fill(int8_t* out, int value, int bytes) { rsed_pie_fill(out, (uint8_t)value * 0x01010101u, bytes / 16); }

static void add_up(const int8_t* in, int pixels, int channels, int32_t* sums)  // up to 4095 pixels
{
    uint8_t vector[64] __attribute__((aligned(16)));
    for (int g = 0; g < channels; g += 16) {
        rsed_pie_sum(in + g, pitch(channels), pixels, vector);
        for (int c = 0; c < 16 && g + c < channels; c++) {
            int32_t v;
            memcpy(&v, place_of_sum(vector, c), 4);
            sums[g + c] = c & 1 ? v >> 12 : (int32_t)((uint32_t)v << 12) >> 12;
        }
    }
}
#endif

// Pixels times one factor for each channel, from a squeeze block: see factor_vectors in network.py. `split` takes 4 bytes
// for each channel: the low 14 bits of 8 coefficients, and then their other bits.
static void scale_pixels(const int8_t* in, int pixels, int ic, const int16_t* head, const uint8_t* factors, int16_t* split, int8_t* out)
{
    const int16_t* table = head + 24;
    for (int c = 0; c < ic; c++) {
        int16_t* to = split + (c & ~7) + c;
        to[0] = table[2 * factors[c]];
        to[8] = table[2 * factors[c] + 1];
    }
#if RSED_NET_PIE
    rsed_pie_scale(in, ic / 16, pixels, split, head, out);
#else
    for (int p = 0; p < pixels; p++) {
        for (int c = 0; c < ic; c++) {
            const int16_t* from = split + (c & ~7) + c;
            const int32_t d = *in++ - head[16];
            const int32_t v = ((from[0] * d) >> 14) + from[8] * d + head[8] * head[0] - (d < 0 ? head[1] : 0);
            *out++ = (int8_t)clamp8(v >> 12);
        }
    }
#endif
}

static void add_bytes(const uint8_t* a, const uint8_t* b, const int32_t* tables, int n, uint8_t* out)
{
    for (; n > 0; n--) *out++ = (uint8_t)clamp8((tables[*a++] + tables[256 + *b++]) >> 20);
}

// The same without tables: see sum_vectors in network.py. n is a multiple of 16.
static void add_vectors(const int8_t* a, const int8_t* b, const int16_t* v, int n, int8_t* out)
{
#if RSED_NET_PIE
    rsed_pie_add(a, b, v, n / 16, out);
#else
    for (; n > 0; n--, a++, b++) {
        const int64_t low = (*a * v[0] + *b * v[1]) * 256 + (int64_t)v[8] * v[2], high = (*a * v[3] + *b * v[4]) * 256 + (int64_t)v[8] * v[5];
        *out++ = (int8_t)clamp8((int32_t)(((low >> 14) + high) >> 20));
    }
#endif
}

// The windows of a 3x3 layer with one input channel and stride 2, each as a pixel with 16 channels. The last 4 have no
// weight. `out` has room for 32 bytes more than the windows.
static void single_channel(const uint8_t* const* rows, int width, int zero, int8_t* out)
{
#if RSED_NET_PIE
    int8_t border[16] __attribute__((aligned(16)));
    rsed_pie_windows_t d = {.places = width / 16, .windows = width / 2, .out = out, .columns = out + 8 * width + 16};
    fill(border, zero, 16);
    fill(d.columns - 16, zero, 16);
    for (int r = 0; r < 3; r++) {
        d.rows[r] = rows[r] ? (const int8_t*)rows[r] : border;
        d.steps[r] = rows[r] ? 16 : 0;
    }
    rsed_pie_windows(&d);
#else
    for (int x = 0; x < width; x += 2) {
        for (int i = 0; i < 16; i++) {
            const int place = x - 1 + i / 4, r = i % 4;
            *out++ = i >= 12 || r == 3 ? 0 : place < 0 || !rows[r] ? (int8_t)zero : (int8_t)rows[r][place];
        }
    }
#endif
}

enum { SUMS = 16 };  // pixels whose sums are kept at once in a row

// One row of results. A missing row is border.
static void deep_row(const uint8_t* const* rows, int k, int channels, int width, int pad, int zero, const int8_t* w, const rsed_channel_t* params,
                     int zout, const int8_t* lut, int stride, int8_t* out, int n, int8_t* scratch)
{
    const int column = 16 * k, step = pitch(channels);
    int8_t *inside = scratch + pad * column, *sums = inside + (width + pad) * column;
    fill(scratch, zero, pad * column);
    fill(inside + width * column, zero, pad * column);
    for (int g = 0; g < channels; g += 16, w += k * column) {
        for (int r = 0; r < k; r++) {
            if (rows[r]) {
                spread((const int8_t*)rows[r] + g, step, width, inside + 16 * r, column, 0);
            } else {
                for (int x = 0; x < width; x++) fill(inside + x * column + 16 * r, zero, 16);
            }
        }
        for (int at = 0; at < n; at += SUMS) {
            const int some = n - at < SUMS ? n - at : SUMS;
            deep_sums(scratch + at * stride * column, w, k, column, stride * column, some, (uint8_t*)sums);
            deep_bytes((const uint8_t*)sums, some, params + g, channels - g < 16 ? channels - g : 16, zout, lut, out + at * step + g, step);
        }
    }
}

// A whole tensor. The result can be at the place of the input: a row is written after the input has passed it.
// Each place keeps its last k rows twice, so that the rows of a window always follow each other.
static void deep_whole(const int8_t* in, int height, int width, int channels, int k, int pad, int stride, int zero, const int8_t* w,
                       const rsed_channel_t* params, int zout, const int8_t* lut, int8_t* out, int out_height, int out_width, int pixels, int8_t* scratch)
{
    const int column = 32 * k, step = pitch(channels), batch = pixels / out_width;
    int8_t *inside = scratch + pad * column, *sums = inside + (width + pad) * column;
    for (int g = 0; g < channels; g += 16, w += 16 * k * k) {
        fill(scratch, zero, (width + 2 * pad) * column);
        int fed = pad;  // rows with the border before the first one
        for (int y = 0; y < out_height; y += batch) {
            const int rows = out_height - y < batch ? out_height - y : batch;
            for (int i = y; i < y + rows; i++) {
                for (; fed < i * stride + k; fed++) {
                    int8_t* to = inside + fed % k * 16;
                    if (fed < height + pad) {
                        spread(in + (fed - pad) * width * step + g, step, width, to, column, 16 * k);
                    } else {
                        for (int x = 0; x < width; x++) {
                            fill(to + x * column, zero, 16);
                            fill(to + x * column + 16 * k, zero, 16);
                        }
                    }
                }
                deep_sums(scratch + i * stride % k * 16, w, k, column, stride * column, out_width, (uint8_t*)sums + (i - y) * out_width * 64);
            }
            deep_bytes((const uint8_t*)sums, rows * out_width, params + g, channels - g < 16 ? channels - g : 16, zout, lut, out + y * out_width * step + g, step);
        }
    }
}
