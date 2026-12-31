// The kernels of rsed_net_kernels.h for the multiply-accumulate unit, with the loops of rsed_net_mac16.S.
#pragma once

static inline int mode_of(int zout, const uint8_t* lut) { return lut ? 2 : zout == -128 ? 0 : 1; }

static inline void set_round(rsed_dots_t* d, const int32_t* params, int zout)
{
    const int right = params[0] & 31;
    d->start = params[0] & ~255;
    d->mult = params[1];
    d->right = right;
    d->plus = 64 + (2 * zout + 1) * (1 << (right - 1));
    d->minus = d->plus - 128;
}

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

static void pointwise(const uint8_t* x16, int pixels, int ic, const int8_t* w, const int32_t* params, int oc, int zout, const uint8_t* lut,
                      uint8_t* out, int pixel_step, int channel_step, uint8_t* weights)
{
    const int groups = (ic + 3) / 4;
    rsed_dots_t d = {.x = x16, .weights = (int16_t*)weights, .out_step = pixel_step, .n = pixels, .lut = lut ? lut + 128 : 0, .groups = groups,
                     .code = rsed_mac16_code[mode_of(zout, lut)][groups <= 8 ? groups : 0]};
    for (int c = 0; c < oc; c++, w += groups * 4, params += 2, out += channel_step) {
        rsed_mac16_weights(w, groups, (int16_t*)weights);
        set_round(&d, params, zout);
        d.out = out;
        rsed_mac16_dots(&d);
    }
}

static void fill_columns(uint8_t* columns, int bytes, int zero)
{
    for (uint32_t *at = (uint32_t*)columns, *end = (uint32_t*)(columns + bytes); at < end;) *at++ = (uint32_t)zero << 16 | (uint32_t)zero;
}

static void deep_row(const uint8_t* const* rows, int k, int offset, int width, int pad, int zero, const int16_t* w, const int32_t* params, int zout,
                     const uint8_t* lut, int stride, uint8_t* out, int out_step, int n, uint8_t* scratch)
{
    const int column = column_places(k) * 2, groups = k == 3 ? 3 : 8;
    int complete = 1;
    for (int r = 0; r < k; r++) complete &= rows[r] != 0;
    fill_columns(scratch, complete ? pad * column : (width + 2 * pad) * column, zero);
    fill_columns(scratch + (pad + width) * column, (pad + 1) * column, zero);
    if (!complete) {
        for (int r = 0; r < k; r++) {
            if (rows[r]) rsed_mac16_copy(rows[r] + offset, 1, width, scratch + pad * column + 2 * r, column);
        }
    } else if (k == 3) {
        rsed_mac16_columns3(rows, offset, width, scratch + pad * column);
    } else {
        rsed_mac16_columns5(rows, offset, width, scratch + pad * column);
    }
    rsed_dots_t d = {.x = scratch, .weights = w, .out = out, .out_step = out_step, .n = n, .lut = lut ? lut + 128 : 0, .groups = groups,
                     .x_step = stride * column - 8 * groups - 4, .code = rsed_mac16_slide_code[mode_of(zout, lut)][k == 3 ? 1 : 2]};
    set_round(&d, params, zout);
    rsed_mac16_dots(&d);
}

static void deep_whole(const uint8_t* in, int height, int width, int channels, int k, int pad, int stride, int zero, const int8_t* w,
                       const int32_t* params, int zout, const uint8_t* lut, uint8_t* out, int out_height, int out_width, uint8_t* scratch)
{
    // The columns are rings: a new row replaces the oldest one, and the filter turns with them.
    const int places = column_places(k), column = places * 2, groups = k == 3 ? 3 : 8, bytes = filter_words(k) * 4;
    uint8_t* columns = scratch + places * bytes;
    unsigned made = 0;
    fill_columns(columns, (width + 2 * pad + 1) * column, zero);
    rsed_dots_t d = {.x = columns, .out_step = channels, .n = out_width, .lut = lut ? lut + 128 : 0, .groups = groups,
                     .x_step = stride * column - 8 * groups - 4, .code = rsed_mac16_slide_code[mode_of(zout, lut)][k == 3 ? 1 : 2]};
    set_round(&d, params, zout);
    int have = pad;  // rows in the columns, with the border before the first one
    int place = pad;  // of the next row
    for (int y = 0, turn = 0; y < out_height; y++) {
        for (; have < y * stride + k; have++) {
            uint8_t* to = columns + pad * column + 2 * place;
            if (have - pad < height) {
                rsed_mac16_copy(in + (have - pad) * width * channels, channels, width, to, column);
            } else {
                for (int x = 0; x < width; x++) to[x * column] = (uint8_t)zero;
            }
            place = place + 1 == places ? 0 : place + 1;
        }
        int16_t* turned = (int16_t*)(scratch + turn * bytes);
        if (!(made >> turn & 1)) {
            made |= 1u << turn;
            memset(turned, 0, bytes);
            for (int r = 0, at = turn; r < k; r++, at = at + 1 == places ? 0 : at + 1) {
                for (int x = 0; x < k; x++) turned[x * places + at] = (int16_t)(w[r * k + x] * 256);
            }
        }
        d.weights = turned;
        d.out = out + y * out_width * channels;
        rsed_mac16_dots(&d);
        turn = (turn + stride) % places;
    }
}
