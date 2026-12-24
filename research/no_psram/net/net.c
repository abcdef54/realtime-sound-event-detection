// The first layers work row by row, so only a few rows of the large layers are in memory. The other layers work on
// whole tensors. A depthwise layer copies a few channels at a time, so its result can replace its input.
#include "net.h"

#include <string.h>

#include "esp_nn.h"
#ifdef NET_HOST
#define conv_s8 esp_nn_conv_s8_ansi
#define dw_s8 esp_nn_depthwise_conv_s8_ansi
#define add_s8 esp_nn_add_elementwise_s8_ansi
#define mul_s8 esp_nn_mul_broadcast_channel_s8_ansi
#define conv_scratch(p)
#define dw_scratch(p)
#else
#define conv_s8 esp_nn_conv_s8
#define dw_s8 esp_nn_depthwise_conv_s8
#define add_s8 esp_nn_add_elementwise_s8
#define mul_s8 esp_nn_mul_broadcast_channel_s8
#define conv_scratch esp_nn_set_conv_scratch_buf
#define dw_scratch esp_nn_set_depthwise_conv_scratch_buf
#endif

enum { CONV, DW, LUT, ADD, MUL, MEAN, STEM };
typedef struct {
    uint8_t kind, k, stride, pad;
    uint16_t group, ih, iw, ic, oh, ow, oc;
    int32_t in, in2, out, tmp, save, t2, t3;  // places in the arena
    int32_t w, bias, mult, shift;             // places in the constants
    int16_t zin, zin2, zout, amin, amax;
    int32_t m[3];
    int8_t s[3];
} net_op_t;
#include "net_table.h"

extern const uint8_t net_blob[];
const int net_arena_bytes = NET_ARENA;
static int8_t* A;
#define C8(at) ((const int8_t*)net_blob + (at))
#define C32(at) ((const int32_t*)(net_blob + (at)))
static int8_t* align16(int8_t* p) { return (int8_t*)(((uintptr_t)p + 15) & ~(uintptr_t)15); }

static int32_t scaled(int32_t x, int32_t mult, int shift)
{
    const int left = shift > 0 ? shift : 0, right = shift > 0 ? 0 : -shift;
    const int64_t ab = (int64_t)(x * (1 << left)) * mult;
    const int32_t high = (int32_t)((ab + (ab >= 0 ? (1 << 30) : (1 - (1 << 30)))) / (1ll << 31));
    const int32_t mask = (int32_t)((1ll << right) - 1), rest = high & mask;
    return (high >> right) + (rest > (mask >> 1) + (high < 0));
}

static void pointwise(const net_op_t* o, const int8_t* in, int w, int h, int ic, const int8_t* weights, int8_t* out, int8_t* tmp)
{
    const data_dims_t id = {w, h, ic, 1}, fd = {1, 1, ic, 0}, od = {w, h, o->oc, 1};
    const conv_params_t p = {.in_offset = -o->zin, .out_offset = o->zout, .stride = {1, 1}, .padding = {0, 0},
                             .dilation = {0, 0}, .activation = {o->amin, o->amax}};
    const quant_data_t q = {.shift = (int32_t*)C32(o->shift), .mult = (int32_t*)C32(o->mult)};
    conv_scratch(align16(tmp));
    conv_s8(&id, in, &fd, weights, C32(o->bias), &od, out, &p, &q);
}

// `ch` channels from `first`, over an input that already has its border.
static void depthwise(const net_op_t* o, const int8_t* in, int w, int h, int first, int ch, int8_t* out, int oh, int8_t* tmp)
{
    const data_dims_t id = {w, h, ch, 1}, fd = {o->k, o->k, 0, 0}, od = {o->ow, oh, ch, 1};
    const dw_conv_params_t p = {.in_offset = -o->zin, .out_offset = o->zout, .ch_mult = 1, .stride = {o->stride, o->stride},
                                .padding = {0, 0}, .dilation = {0, 0}, .activation = {o->amin, o->amax}};
    const quant_data_t q = {.shift = (int32_t*)C32(o->shift) + first, .mult = (int32_t*)C32(o->mult) + first};
    dw_scratch(align16(tmp));
    dw_s8(&id, in, &fd, C8(o->w) + o->k * o->k * first, C32(o->bias) + first, &od, out, &p, &q);
}

static void lookup(const int8_t* lut, const int8_t* in, int8_t* out, int n)
{
    lut += 128;
    for (; n >= 4; n -= 4, in += 4, out += 4) {
        out[0] = lut[in[0]];
        out[1] = lut[in[1]];
        out[2] = lut[in[2]];
        out[3] = lut[in[3]];
    }
    while (n-- > 0) *out++ = lut[*in++];
}

static void add(const net_op_t* o, const int8_t* a, const int8_t* b, int8_t* out, int n)
{
    add_s8(a, b, -o->zin, -o->zin2, o->m[0], o->m[1], o->s[0], o->s[1], 20, out, o->zout, o->m[2], o->s[2], -128, 127, n);
}

// ---- rows ----
static struct { int16_t have, made; } g_row[NET_ROLL];

static void row_out(int i, int8_t* row);

static void row_window(int i, const int8_t* row)  // NULL: a border row
{
    const net_op_t* o = &net_ops[i];
    const int wide = o->iw + 2 * o->pad, bytes = wide * o->ic;
    int8_t* win = align16(A + o->tmp);
    int8_t* at = win + g_row[i].have * bytes;
    if (row) {
        memcpy(at + o->pad * o->ic, row, o->iw * o->ic);  // the side borders stay in place
    } else {
        memset(at, o->zin, bytes);
    }
    if (++g_row[i].have < o->k) return;
    int8_t* out = A + o->out + (i == NET_ROLL - 1 ? g_row[i].made * o->ow * o->oc : 0);
    int8_t* tmp = A + NET_ROLL_SCRATCH;
    if (o->kind == STEM) {
        int8_t* patches = align16(tmp);
        for (int x = 0; x < o->ow; x++) {
            int8_t* p = patches + 16 * x;
            memcpy(p, win + 2 * x, 4);
            memcpy(p + 4, win + wide + 2 * x, 4);
            memcpy(p + 8, win + 2 * wide + 2 * x, 4);
            memset(p + 12, 0, 4);
        }
        pointwise(o, patches, o->ow, 1, 16, C8(o->w), out, patches + 16 * o->ow);
    } else {
        depthwise(o, win, wide, o->k, 0, o->ic, out, 1, tmp);
    }
    g_row[i].have = o->k - o->stride;
    memmove(win, win + o->stride * bytes, g_row[i].have * bytes);
    row_out(i, out);
}

// Row `made` of operator i is ready in `row`: hand it to the next operators.
static void row_out(int i, int8_t* row)
{
    for (;;) {
        const net_op_t* o = &net_ops[i];
        const int made = g_row[i].made++, bytes = o->ow * o->oc;
        if (o->save >= 0) memcpy(A + o->save + (made & 1) * bytes, row, bytes);
        if (++i == NET_ROLL) return;
        o = &net_ops[i];
        if (o->kind == DW) {
            row_window(i, row);
            return;
        }
        int8_t* out = A + o->out;
        if (o->kind == CONV) pointwise(o, row, o->iw, 1, o->ic, C8(o->w), out, A + NET_ROLL_SCRATCH);
        if (o->kind == LUT) lookup(C8(o->w), row, out, o->ow * o->oc);
        if (o->kind == ADD) add(o, row, A + o->in2 + (g_row[i].made & 1) * o->ow * o->oc, out, o->ow * o->oc);
        row = out;
    }
}

static void rows(const int8_t* spectrum)
{
    for (int i = 0; i < NET_ROLL; i++) {
        const net_op_t* o = &net_ops[i];
        g_row[i].have = g_row[i].made = 0;
        if (o->tmp >= 0) {
            memset(align16(A + o->tmp), o->zin, o->k * (o->iw + 2 * o->pad) * o->ic);
            g_row[i].have = o->pad;
        }
    }
    for (int y = 0; y < net_ops[0].ih; y++) row_window(0, spectrum + y * net_ops[0].iw);
    for (int i = 0; i < NET_ROLL; i++) {
        while (net_ops[i].tmp >= 0 && g_row[i].made < net_ops[i].oh) row_window(i, NULL);
    }
}

// ---- whole tensors ----
static void whole_depthwise(const net_op_t* o)
{
    const int G = o->group, pw = o->iw + 2 * o->pad, ph = o->ih + 2 * o->pad;
    int8_t* padded = align16(A + o->tmp);
    int8_t* made = padded + o->t2 - 16;
    for (int c = 0; c < o->ic; c += G) {
        memset(padded, o->zin, ph * pw * G);
        const int8_t* from = A + o->in + c;
        for (int y = 0; y < o->ih; y++) {
            int8_t* to = padded + ((y + o->pad) * pw + o->pad) * G;
            for (int x = 0; x < o->iw; x++, from += o->ic, to += G) memcpy(to, from, G);
        }
        depthwise(o, padded, pw, ph, c, G, made, o->oh, padded + o->t3 - 16);
        int8_t* to = A + o->out + c;
        const int8_t* m = made;
        for (int n = o->oh * o->ow; n; n--, to += o->oc, m += G) memcpy(to, m, G);
    }
}

static void mean(const net_op_t* o, const int8_t* in, int8_t* out)
{
    const int n = o->ih * o->iw;
    for (int c = 0; c < o->ic; c++) {
        int32_t sum = -o->zin * n;
        for (int i = 0; i < n; i++) sum += in[i * o->ic + c];
        const int32_t v = scaled(sum, o->m[0], o->s[0]) + o->zout;
        out[c] = (int8_t)(v < -128 ? -128 : v > 127 ? 127 : v);
    }
}

void net_run(const int8_t* spectrum, int8_t* arena)
{
    A = arena;
    rows(spectrum);
    for (int i = NET_ROLL; i < NET_OPS; i++) {
        const net_op_t* o = &net_ops[i];
        const int8_t* in = A + o->in;
        int8_t* out = A + o->out;
        const int n = o->ih * o->iw * o->ic;
        switch (o->kind) {
            case CONV: pointwise(o, in, o->iw, o->ih, o->ic, C8(o->w), out, A + o->tmp); break;
            case DW: whole_depthwise(o); break;
            case LUT: lookup(C8(o->w), in, out, n); break;
            case ADD: add(o, in, A + o->in2, out, n); break;
            case MUL: mul_s8(in, A + o->in2, -o->zin, -o->zin2, out, o->zout, o->m[0], o->s[0], -128, 127, o->ih * o->iw, o->ic); break;
            case MEAN: mean(o, in, out); break;
        }
    }
}

int net_outputs(void) { return NET_OUTPUTS; }

const int8_t* net_output(const int8_t* arena, int k, int* len)
{
    if (len) *len = net_out_len[k];
    return arena + net_out_at[k];
}
