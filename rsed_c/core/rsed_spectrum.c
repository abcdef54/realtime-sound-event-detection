#include "rsed_spectrum.h"

#include <math.h>
#include <string.h>

#include "rsed_mel_tables.h"
#include "rsed_spectrum_tables.h"

enum { N = RSED_N_FFT, HALF = N / 2, WIN = RSED_WIN_LENGTH, EDGE = (N - WIN) / 2, BANDS = RSED_N_MELS };

// The first byte of `guess` belongs to floats that start with these bits: 2^-14. All smaller ones share it.
enum { GUESS_SHIFT = 20, GUESS_FIRST = (127 - 14) << (23 - GUESS_SHIFT) };

#if defined(__XTENSA__)
#include <xtensa/config/core-isa.h>
#endif
#if !defined(RSED_SPECTRUM_FPU) && defined(__XTENSA__) && XCHAL_HAVE_FP && XCHAL_HAVE_LOOPS
#define RSED_SPECTRUM_FPU 1  // the loops of rsed_spectrum_fpu.S
void rsed_fpu_window(const int16_t* x, float* z, const float* hann);
void rsed_fpu_fft(float* z, const float* turns);
void rsed_fpu_split(const float* z, float* power, const void* table);
void rsed_fpu_bands(const rsed_spectrum_t* s, const float* power, uint8_t* out, const float* w, const uint16_t* start,
                    const uint16_t* count);
#endif

typedef union {
    float f;
    uint32_t u;
} bits_t;

// ---- from the power of a band to its byte ----

// (log(power) + 4.5) / 5 as a byte. The logarithm is that of rsed_mel.c. A band has four times its power here.
typedef struct {
    float scale;
    int zero;
    float log[128], inverse[128];  // of 1 + j / 128
} logarithm_t;

static int level(const logarithm_t* l, float power4)
{
    const float power = power4 * 0.25f + 0.00001f;
    bits_t v = {power};
    const int e = (int)(v.u >> 23) - 127, j = (int)(v.u >> 16 & 0x7f);
    v.u = (v.u & 0x007fffffu) | 0x3f800000u;
    const float start = 1.0f + (float)j * (1.0f / 128.0f);
    const float u = (v.f - start) * l->inverse[j];
    const float p = fmaf(u, fmaf(u, fmaf(-u, 0.25f, 1.0f / 3.0f), -0.5f), 1.0f);
    const float y = fmaf(u, p, fmaf((float)e, 0.693147180559945f, l->log[j]));
    const long value = lrintf((y + 4.5f) * 0.2f / l->scale) + l->zero;
    return value < 0 ? 0 : value > 255 ? 255 : (int)value;
}

void rsed_spectrum_open(rsed_spectrum_t* s, float scale, int zero)
{
    logarithm_t l = {.scale = scale, .zero = zero};
    for (int j = 0; j < 128; j++) {
        l.log[j] = (float)log(1.0 + j / 128.0);
        l.inverse[j] = (float)(1.0 / (1.0 + j / 128.0));
    }
    const uint32_t infinity = 0x7f800000u;
    bits_t limit = {.u = 0};
    s->limit[0] = 0.0f;
    for (int v = 1; v <= 256; v++) {
        uint32_t low = limit.u, high = infinity;  // Positive floats have the order of their bits.
        while (low < high && v < 256) {
            const bits_t middle = {.u = low + (high - low) / 2};
            if (level(&l, middle.f) >= v) {
                high = middle.u;
            } else {
                low = middle.u + 1;
            }
        }
        limit.u = high;
        s->limit[v] = limit.f;
    }
    for (int i = 0, v = 0; i < 256; i++) {
        const bits_t first = {.u = i ? (uint32_t)(GUESS_FIRST + i) << GUESS_SHIFT : 0};
        while (v < 255 && s->limit[v + 1] <= first.f) v++;
        s->guess[i] = (uint8_t)v;
    }
}

// ---- the parts of a frame ----

#if !RSED_SPECTRUM_FPU
// The audio with pre-emphasis and window, and the first step of the FFT. `x`: 801 samples
static void window(const int16_t* x, float* z)
{
    const float scale = 1.0f / 32768.0f;
    for (int n = 0; n < HALF; n++) {
        const int a = n - EDGE, b = n + HALF - EDGE;
        const float low = a < 0 ? 0.0f : rsed_hann[a] * (x[a] * scale * -RSED_PREEMPHASIS + x[a + 1] * scale);
        const float high = b >= WIN ? 0.0f : rsed_hann[b] * (x[b] * scale * -RSED_PREEMPHASIS + x[b + 1] * scale);
        z[n] = low + high;
        z[n + HALF] = low - high;
    }
}

// The other eight steps, two at a time. The result is in bit-reversed order.
static inline void turn(float* a, float* b, const float* w)
{
    const float re = fmaf(w[1], b[1], w[0] * b[0]), im = fmaf(-w[1], b[0], w[0] * b[1]);
    b[0] = a[0] - re;
    b[1] = a[1] - im;
    a[0] += re;
    a[1] += im;
}

static void fft(float* z)
{
    for (int q = 64, blocks = 2; q; q >>= 2, blocks <<= 2) {
        for (int j = 0; j < blocks; j++, z += 8 * q) {
            for (float* a = z; a < z + 2 * q; a += 2) {
                float *b = a + 2 * q, *c = b + 2 * q, *d = c + 2 * q;
                turn(a, c, rsed_fft_turn + 2 * j);
                turn(b, d, rsed_fft_turn + 2 * j);
                turn(a, b, rsed_fft_turn + 4 * j);
                turn(c, d, rsed_fft_turn + 4 * j + 2);
            }
        }
        z -= 1024;
    }
}

// Four times the power of the bins 1 to 511 of the real FFT
static void split(const float* z, float* power)
{
    for (int k = 1; k <= HALF / 2; k++) {
        const float re = rsed_fft_split[k - 1].re, im = rsed_fft_split[k - 1].im;
        const float *a = z + 2 * rsed_fft_split[k - 1].place, *b = z + 2 * rsed_fft_split[k - 1].mirror;
        const float er = a[0] + b[0], ei = a[1] - b[1], or = b[1] + a[1], oi = b[0] - a[0];
        const float mr = fmaf(oi, im, fmaf(-or, re, er)), mi = fmaf(oi, re, fmaf(or, im, -ei));
        const float xr = fmaf(-oi, im, fmaf(or, re, er)), xi = fmaf(oi, re, fmaf(or, im, ei));
        power[HALF - k] = fmaf(mr, mr, mi * mi);
        power[k] = fmaf(xr, xr, xi * xi);
    }
}

static void bands(const rsed_spectrum_t* s, const float* power, uint8_t* out)
{
    const float* w = rsed_mel_w;
    for (int b = 0; b < BANDS; b++) {
        const float* p = power + rsed_mel_start[b];
        bits_t sum = {0.0f};
        for (int j = 0; j < rsed_mel_count[b]; j++) sum.f = fmaf(*w++, *p++, sum.f);
        const int at = (int)(sum.u >> GUESS_SHIFT) - GUESS_FIRST;
        int v = s->guess[at < 0 ? 0 : at > 255 ? 255 : at];
        while (sum.f >= s->limit[v + 1]) v++;
        out[b] = (uint8_t)v;
    }
}
#endif

// A frame at the edge of the clip mirrors the audio, after the pre-emphasis.
static void edge_window(const int16_t* pcm, int n_samples, int start, float* z)
{
    const float scale = 1.0f / 32768.0f;
    const int last = n_samples - 2;
    float samples[N];
    memset(samples, 0, sizeof samples);
    for (int m = 0; m < WIN; m++) {
        int k = start + m;
        k = k < 0 ? -k : k > last ? 2 * last - k : k;
        samples[EDGE + m] = rsed_hann[m] * (pcm[k] * scale * -RSED_PREEMPHASIS + pcm[k + 1] * scale);
    }
    for (int n = 0; n < HALF; n++) {
        z[n] = samples[n] + samples[n + HALF];
        z[n + HALF] = samples[n] - samples[n + HALF];
    }
}

void rsed_spectrum_frame(const rsed_spectrum_t* s, const int16_t* pcm, int n_samples, int t, uint8_t* out)
{
    float z[N] __attribute__((aligned(16)));
    float power[HALF];
    const int start = t * RSED_HOP - WIN / 2;
    if (start >= 0 && start + WIN < n_samples) {
#if RSED_SPECTRUM_FPU
        rsed_fpu_window(pcm + start, z, rsed_hann);
#else
        window(pcm + start, z);
#endif
    } else {
        edge_window(pcm, n_samples, start, z);
    }
#if RSED_SPECTRUM_FPU
    rsed_fpu_fft(z, rsed_fft_turn);
    rsed_fpu_split(z, power, rsed_fft_split);
    rsed_fpu_bands(s, power, out, rsed_mel_w, rsed_mel_start, rsed_mel_count);
#else
    fft(z);
    split(z, power);
    bands(s, power, out);
#endif
}
