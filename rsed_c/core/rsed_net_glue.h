// The kernels of rsed_net_kernels.h for the multiply-accumulate unit, with the loops of rsed_net_mac16.S.
#pragma once
#include <stddef.h>

_Static_assert(offsetof(rsed_points_t, code) == 48 && offsetof(rsed_deep_t, code) == 100, "rsed_net_mac16.S uses these offsets");

static inline int mode_of(int zout, const uint8_t* lut) { return lut ? 2 : zout == -128 ? 0 : 1; }

static void widen(const uint8_t* in, int pixels, int ic, uint8_t* out)
{
    if (ic % 4 == 0) {
        rsed_mac16_widen(in, pixels * (ic / 4), out);
        return;
    }
    const int wide = ((ic + 3) & ~3) * 2;
    memset(out, 0, pixels * wide);
    for (; pixels > 0; pixels--, in += ic, out += wide) {
        for (int c = 0; c < ic; c++) out[slot16(c)] = in[c];
    }
}

static void widen_scaled(const uint8_t* in, int pixels, int ic, int zero, const uint8_t* factors, int factor_zero, const rsed_round_t* q, uint8_t* out)
{
    const int wide = ((ic + 3) & ~3) * 2;
    memset(out, 0, pixels * wide);
    int32_t round[6] = {0, zero, q->mult, q->plus, q->minus, q->right};
    for (int c = 0; c < ic; c++) {
        round[0] = (factors[c] - factor_zero) * 256;
        rsed_mac16_scale(in + c, ic, pixels, out + slot16(c), wide, round);
    }
}

static void pointwise(const uint8_t* x16, int pixels, int ic, const int8_t* w, const int32_t* params, int oc, int zout, const uint8_t* lut,
                      uint8_t* out, int pixel_step, int channel_step, uint8_t* weights)
{
    const int groups = (ic + 3) / 4;
    rsed_points_t d = {x16 - 4, w, params, out, pixel_step, channel_step, pixels, groups, oc, (int16_t*)(weights - 4), 2 * zout + 1, lut ? lut + 128 : 0,
                       rsed_mac16_points_code[mode_of(zout, lut)][groups <= 12 ? groups : 0]};
    rsed_mac16_points(&d);
}

static void fill_columns(uint8_t* columns, int bytes, int zero)
{
    for (uint32_t *at = (uint32_t*)columns, *end = (uint32_t*)(columns + bytes); at < end;) *at++ = (uint32_t)zero << 16 | (uint32_t)zero;
}

static void deep_rows(const uint8_t* const* rows, int k, int channels, int offset_step, int width, int pad, int zero, const int16_t* w,
                      const int32_t* params, int zout, const uint8_t* lut, int stride, uint8_t* out, int out_step, int channel_step, int n, uint8_t* scratch)
{
    const int column = column_places(k) * 2, groups = k == 3 ? 3 : 8;
    int complete = 1;
    for (int r = 0; r < k; r++) complete &= rows[r] != 0;
    uint8_t* inside = scratch + pad * column;
    fill_columns(scratch, complete ? pad * column : (width + 2 * pad) * column, zero);
    fill_columns(inside + width * column, (pad + 1) * column, zero);
    rsed_deep_t d = {.out_step = out_step, .n = n, .columns = scratch - 4, .x_step = stride * column - 8 * groups, .zero2 = 2 * zout + 1,
                     .lut = lut ? lut + 128 : 0, .code = rsed_mac16_deep_code[mode_of(zout, lut)][k == 5]};
    for (int c = 0, offset = 0; c < channels; c++, offset += offset_step, params += 2, w += 2 * filter_words(k)) {
        if (!complete) {
            for (int r = 0; r < k; r++) {
                if (rows[r]) rsed_mac16_copy(rows[r] + offset, 1, width, inside + 2 * r, column);
            }
        } else if (c && !offset_step) {
            // the same input as the channel before
        } else if (k == 3) {
            rsed_mac16_columns3(rows, offset, width, inside);
        } else {
            rsed_mac16_columns5(rows, offset, width, inside);
        }
        d.turned = (const uint8_t*)w - 4;
        d.start = params[0];
        d.mult = params[1];
        d.out = out + (channel_step ? c * channel_step : slot16(c));
        d.rows = 1;
        d.feed = 0;
        rsed_mac16_deep(&d);
    }
}

// The filter in the order of the columns, for each place that the oldest row can have.
static void turn3(const int8_t* w, uint32_t* out)
{
    for (int x = 0; x < 3; x++, w++, out += 2) {
        const uint32_t w0 = (uint8_t)w[0], w1 = (uint8_t)w[3], w2 = (uint8_t)w[6];
        const uint32_t a = w0 << 8 | w1 << 24, b = w2 << 8, c = w0 << 24, e = w1 << 8 | w2 << 24;
        out[0] = out[13] = a;
        out[1] = out[12] = b;
        out[6] = out[19] = c;
        out[7] = out[18] = e;
    }
}

static void turn5(const int8_t* w, uint32_t* out)
{
    for (int t = 0; t < 6; t++) out[16 * t + 15] = 0;
    for (int x = 0; x < 5; x++, w++, out += 3) {
        const uint32_t w0 = (uint8_t)w[0], w1 = (uint8_t)w[5], w2 = (uint8_t)w[10], w3 = (uint8_t)w[15], w4 = (uint8_t)w[20];
        const uint32_t a = w0 << 8 | w1 << 24, b = w2 << 8 | w3 << 24, c = w4 << 8;
        out[0] = out[33] = out[66] = a;
        out[1] = out[34] = out[64] = b;
        out[2] = out[32] = out[65] = c;
        const uint32_t e = w0 << 24, f = w1 << 8 | w2 << 24, g = w3 << 8 | w4 << 24;
        out[16] = out[49] = out[82] = e;
        out[17] = out[50] = out[80] = f;
        out[18] = out[48] = out[81] = g;
    }
}

static void deep_whole(const uint8_t* in, int height, int width, int channels, int k, int pad, int stride, int zero, const int8_t* w,
                       const int32_t* params, int zout, const uint8_t* lut, uint8_t* out, int out_height, int out_width, uint8_t* scratch)
{
    // The columns are rings: a new row replaces the oldest one, and the filter turns with them.
    const int places = column_places(k), column = places * 2, groups = k == 3 ? 3 : 8, bytes = filter_words(k) * 4;
    uint8_t *columns = scratch + places * bytes, *inside = columns + pad * column;
    fill_columns(columns, (width + 2 * pad + 1) * column, zero);
    rsed_deep_t d = {.in_step = channels, .width = width, .out_step = channels, .n = out_width, .columns = columns - 4, .turns_bytes = places * bytes,
                     .turn_step = stride * bytes, .turns_end = scratch - 4 + places * bytes, .place_end = inside + column, .places2 = column,
                     .column = column, .stride = stride, .x_step = stride * column - 8 * groups, .zero2 = 2 * zout + 1, .lut = lut ? lut + 128 : 0,
                     .zero = zero, .code = rsed_mac16_deep_code[mode_of(zout, lut)][k == 5]};
    for (int c = 0; c < channels; c++, w += k * k, params += 2) {
        if (k == 3) {
            turn3(w, (uint32_t*)scratch);
        } else {
            turn5(w, (uint32_t*)scratch);
        }
        if (c) {  // the border before the first row
            for (int r = 0; r < pad; r++) {
                uint8_t* to = inside + 2 * r;
                for (int x = 0; x < width; x++, to += column) *to = (uint8_t)zero;
            }
        }
        d.in = in + c;
        d.height = height;
        d.out = out + c;
        d.rows = out_height;
        d.turned = scratch - 4;
        d.place = inside + 2 * pad;
        d.feed = k - pad;
        d.start = params[0];
        d.mult = params[1];
        rsed_mac16_deep(&d);
    }
}
