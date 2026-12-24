// Faster INT8 kernels for the Xtensa chips without vector instructions. They use the 16-bit multiply-accumulate unit
// (MAC16) that the ESP32 and ESP32-S3 have. The ESP32-S2 does not have it. The results equal those of ESP-NN.
#pragma once
#include "common_functions.h"
static int16_t g_wide[4096 + 4] __attribute__((aligned(8)));  // some input pixels as 16-bit numbers
static int16_t g_row_w[512 + 4] __attribute__((aligned(8)));  // the weights of one output channel

// Sum of a[i] * b[i] for 4 * n values. Both arrays are aligned to 4 bytes, and one word past the end is read.
static inline __attribute__((always_inline)) int32_t dot16(const int16_t* a, const int16_t* b, int n)
{
    int32_t sum;
    asm volatile(
        "addi %[a], %[a], -4\n addi %[b], %[b], -4\n movi.n %[s], 0\n wsr.acclo %[s]\n wsr.acchi %[s]\n"
        "ldinc m0, %[a]\n ldinc m2, %[b]\n"
        "loopnez %[n], 1f\n"
        "mula.dd.ll.ldinc m1, %[a], m0, m2\n"
        "mula.dd.hh.ldinc m3, %[b], m0, m2\n"
        "mula.dd.ll.ldinc m0, %[a], m1, m3\n"
        "mula.dd.hh.ldinc m2, %[b], m1, m3\n"
        "1:\n rsr.acclo %[s]\n"
        : [s] "=&a"(sum), [a] "+a"(a), [b] "+a"(b), [n] "+a"(n) : : "memory");
    return sum;
}

// The rounding of TensorFlow Lite, with fewer steps. `mult` is never negative.
typedef struct { int32_t mult, half; int left, right; } scale_t;
static inline scale_t scale_of(int32_t mult, int32_t shift)
{
    const int right = shift > 0 ? 0 : -shift;
    return (scale_t){mult, right ? 1 << (right - 1) : 0, shift > 0 ? shift : 0, right};
}
static inline int32_t apply(int32_t v, const scale_t* q)
{
    v = (int32_t)(((int64_t)(v << q->left) * q->mult + (1 << 30)) >> 31);
    return q->right ? (v + q->half + (v >> 31)) >> q->right : v;
}
static inline int8_t finish(int32_t v, const scale_t* q, int zout, int amin, int amax)
{
    v = apply(v, q) + zout;
    return (int8_t)(v < amin ? amin : v > amax ? amax : v);
}

static void fast_pointwise(const int8_t* in, int pixels, int ic, const int8_t* w, const int32_t* bias, const int32_t* mult,
                           const int32_t* shift, int oc, int zin, int zout, int amin, int amax, int8_t* out)
{
    const int wide = (ic + 3) & ~3, most = 4096 / wide;
    memset(g_row_w, 0, (wide + 4) * 2);
    while (pixels > 0) {
        const int px = pixels < most ? pixels : most;
        int16_t* to = g_wide;
        for (int p = 0; p < px; p++) {
            int i = 0;
            for (; i < ic; i++) *to++ = (int16_t)(*in++ - zin);
            for (; i < wide; i++) *to++ = 0;
        }
        const int8_t* wp = w;
        for (int c = 0; c < oc; c++) {
            for (int i = 0; i < ic; i++) g_row_w[i] = *wp++;
            int8_t* at = out + c;
            const int32_t b = bias[c];
            const scale_t q = scale_of(mult[c], shift[c]);
            for (int p = 0; p < px; p++, at += oc) *at = finish(dot16(g_wide + p * wide, g_row_w, wide / 4) + b, &q, zout, amin, amax);
        }
        out += px * oc;
        pixels -= px;
    }
}

// Input with its border. One channel at a time, as 16-bit numbers.
static void fast_depthwise(const int8_t* in, int iw, int ih, int ch, int k, int stride, const int8_t* w, const int32_t* bias,
                           const int32_t* mult, const int32_t* shift, int zin, int zout, int amin, int amax, int8_t* out, int ow, int oh)
{
    for (int c = 0; c < ch; c++) {
        for (int i = 0, n = iw * ih; i < n; i++) g_wide[i] = (int16_t)(in[i * ch + c] - zin);
        int32_t v[25];
        for (int i = 0; i < k * k; i++) v[i] = w[i * ch + c];
        const int32_t b = bias[c];
            const scale_t q = scale_of(mult[c], shift[c]);
        int8_t* at = out + c;
        for (int y = 0; y < oh; y++) {
            const int16_t* r = g_wide + y * stride * iw;
            for (int x = 0; x < ow; x++, r += stride, at += ch) {
                int32_t sum = b;
                const int16_t* a = r;
                if (k == 3) {
                    sum += a[0] * v[0] + a[1] * v[1] + a[2] * v[2];
                    a += iw;
                    sum += a[0] * v[3] + a[1] * v[4] + a[2] * v[5];
                    a += iw;
                    sum += a[0] * v[6] + a[1] * v[7] + a[2] * v[8];
                } else {
                    const int32_t* vv = v;
                    for (int j = 0; j < 5; j++, a += iw, vv += 5) sum += a[0] * vv[0] + a[1] * vv[1] + a[2] * vv[2] + a[3] * vv[3] + a[4] * vv[4];
                }
                *at = finish(sum, &q, zout, amin, amax);
            }
        }
    }
}

// Each input has only 256 values, so their scaled forms come from a table.
static int32_t g_add[2][256];
static void fast_add(const int8_t* a, const int8_t* b, int za, int zb, const int32_t* m, const int8_t* sh, int zout, int8_t* out, int n)
{
    const scale_t qa = scale_of(m[0], sh[0]), qb = scale_of(m[1], sh[1]), q = scale_of(m[2], sh[2]);
    for (int i = -128; i < 128; i++) {
        g_add[0][i + 128] = apply((i - za) * (1 << 20), &qa);
        g_add[1][i + 128] = apply((i - zb) * (1 << 20), &qb);
    }
    const int32_t *ta = g_add[0] + 128, *tb = g_add[1] + 128;
    while (n-- > 0) *out++ = finish(ta[*a++] + tb[*b++], &q, zout, -128, 127);
}

static void fast_mul(const int8_t* in, const int8_t* by, int zin, int zby, int8_t* out, int zout, int32_t m, int32_t sh, int pixels, int ch)
{
    const scale_t q = scale_of(m, sh);
    while (pixels-- > 0) {
        for (int c = 0; c < ch; c++) *out++ = finish((*in++ - zin) * (by[c] - zby), &q, zout, -128, 127);
    }
}
