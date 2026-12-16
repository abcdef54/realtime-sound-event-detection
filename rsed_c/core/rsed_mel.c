#include "rsed_mel.h"

#include <math.h>
#include <string.h>

#ifdef RSED_BENCH_FRAME_MN06
#include "frame_mn06_mel_tables.h"
#else
#include "rsed_mel_tables.h"
#endif

#ifdef RSED_MEL_ESP_DSP
#include "dsps_fft2r.h"
#endif

#define HALF (RSED_N_FFT / 2)  // 512-point complex FFT for the 1024-point real FFT
#define PAD (RSED_N_FFT / 2)   // center=True reflect padding
#define WIN_OFF ((RSED_N_FFT - RSED_WIN_LENGTH) / 2)

static float rf_re[HALF], rf_im[HALF];  // exp(-2 pi i k / N_FFT), k < HALF (real-FFT split)
#ifndef RSED_MEL_ESP_DSP
static float tw_re[HALF / 2], tw_im[HALF / 2];  // exp(-2 pi i k / HALF), k < HALF/2
static uint16_t bitrev[HALF];
#endif
static int ready = 0;
static int n_power_bins = HALF;  // highest FFT bin any mel filter uses + 1
static float log_c[128], inv_c[128];  // log(1 + j/128), 1 / (1 + j/128) for fast_logf

static uint32_t (*prof_clock)(void) = 0;
static uint64_t* prof = 0;

void rsed_mel_set_profiler(uint32_t (*clock)(void), uint64_t p[5])
{
    prof_clock = clock;
    prof = p;
}

#define PROF_MARK(i)                              \
    do {                                          \
        if (prof_clock) {                         \
            uint32_t now_ = prof_clock();         \
            prof[i] += (uint32_t)(now_ - last_);  \
            last_ = now_;                         \
        }                                         \
    } while (0)

void rsed_mel_init(void)
{
    if (ready) {
        return;
    }
    const double pi = 3.14159265358979323846;
    for (int j = 0; j < 128; j++) {
        log_c[j] = (float)log(1.0 + j / 128.0);
        inv_c[j] = (float)(1.0 / (1.0 + j / 128.0));
    }
    for (int k = 0; k < HALF; k++) {
        rf_re[k] = (float)cos(-2.0 * pi * k / RSED_N_FFT);
        rf_im[k] = (float)sin(-2.0 * pi * k / RSED_N_FFT);
    }
#ifdef RSED_MEL_ESP_DSP
    dsps_fft2r_init_fc32(NULL, HALF);
#else
    for (int k = 0; k < HALF / 2; k++) {
        tw_re[k] = (float)cos(-2.0 * pi * k / HALF);
        tw_im[k] = (float)sin(-2.0 * pi * k / HALF);
    }
    int bits = 0;
    while ((1 << bits) < HALF) {
        bits++;
    }
    for (int i = 0; i < HALF; i++) {
        int r = 0;
        for (int b = 0; b < bits; b++) {
            r |= ((i >> b) & 1) << (bits - 1 - b);
        }
        bitrev[i] = (uint16_t)r;
    }
#endif
    n_power_bins = 0;
    for (int b = 0; b < RSED_N_MELS; b++) {
        const int hi = rsed_mel_start[b] + rsed_mel_count[b];
        n_power_bins = hi > n_power_bins ? hi : n_power_bins;
    }
    ready = 1;
}

int rsed_mel_frames(int n_samples)
{
    return 1 + (n_samples - 1) / RSED_HOP;
}

#ifndef RSED_MEL_ESP_DSP
// In-place complex FFT of size HALF on interleaved (re, im) data in natural order.
static void fft_half(float* z)
{
    for (int i = 0; i < HALF; i++) {  // bit-reversal permutation
        const int j = bitrev[i];
        if (j > i) {
            float t = z[2 * i];
            z[2 * i] = z[2 * j];
            z[2 * j] = t;
            t = z[2 * i + 1];
            z[2 * i + 1] = z[2 * j + 1];
            z[2 * j + 1] = t;
        }
    }
    for (int len = 2; len <= HALF; len <<= 1) {
        const int step = HALF / len;
        const int h = len >> 1;
        for (int i = 0; i < HALF; i += len) {
            for (int j = 0; j < h; j++) {
                const float wr = tw_re[j * step], wi = tw_im[j * step];
                float* a = z + 2 * (i + j);
                float* b = a + 2 * h;
                const float xr = b[0] * wr - b[1] * wi;
                const float xi = b[0] * wi + b[1] * wr;
                b[0] = a[0] - xr;
                b[1] = a[1] - xi;
                a[0] += xr;
                a[1] += xi;
            }
        }
    }
}
#endif

// Natural log for x > 0 (normal floats) without divisions (the ESP32-S3 FPU has no fast divide):
// x = 2^e * m, m in [1, 2); c = 1 + j/128 from the top 7 mantissa bits, log m = log c + log1p((m - c) / c)
// with 1/c and log c from tables and a 4-term series (|u| < 1/128). Absolute error about 1e-8.
static inline float fast_logf(float x)
{
    union {
        float f;
        uint32_t u;
    } v = {x};
    const int e = (int)((v.u >> 23) & 0xff) - 127;
    const int j = (int)((v.u >> 16) & 0x7f);
    v.u = (v.u & 0x007fffffu) | 0x3f800000u;  // m in [1, 2)
    const float u = (v.f - (1.0f + (float)j * (1.0f / 128.0f))) * inv_c[j];
    const float p = u * (1.0f + u * (-0.5f + u * (1.0f / 3.0f - 0.25f * u)));
    return (float)e * 0.693147180559945f + log_c[j] + p;
}

void rsed_mel_frame(const int16_t* pcm, int n_samples, int t, float* out, int stride)
{
    // z is the 1024-sample windowed frame; read as interleaved complex it is z[n] = x[2n] + i x[2n+1].
#ifdef _MSC_VER
    __declspec(align(16)) float z[RSED_N_FFT];
#else
    float z[RSED_N_FFT] __attribute__((aligned(16)));
#endif
    float power[HALF];
    float mel[RSED_N_MELS];
    uint32_t last_ = prof_clock ? prof_clock() : 0;

    const int L = n_samples - 1;              // length of the pre-emphasised signal
    const int k0 = t * RSED_HOP - PAD + WIN_OFF;  // pre-emphasised index of window sample 0
    const float scale = 1.0f / 32768.0f;
    memset(z, 0, WIN_OFF * sizeof(float));
    memset(z + WIN_OFF + RSED_WIN_LENGTH, 0, (RSED_N_FFT - WIN_OFF - RSED_WIN_LENGTH) * sizeof(float));
    float* w = z + WIN_OFF;
    if (k0 >= 0 && k0 + RSED_WIN_LENGTH <= L) {  // interior frame: no reflection
        const int16_t* x = pcm + k0;
        for (int m = 0; m < RSED_WIN_LENGTH; m++) {
            const float x0 = (float)x[m] * scale, x1 = (float)x[m + 1] * scale;
            w[m] = rsed_hann[m] * (-RSED_PREEMPHASIS * x0 + x1);
        }
    } else {  // edge frame: reflect padding (torch.stft center=True, pad_mode="reflect")
        for (int m = 0; m < RSED_WIN_LENGTH; m++) {
            int k = k0 + m;
            k = k < 0 ? -k : (k >= L ? 2 * (L - 1) - k : k);
            const float x0 = (float)pcm[k] * scale, x1 = (float)pcm[k + 1] * scale;
            w[m] = rsed_hann[m] * (-RSED_PREEMPHASIS * x0 + x1);
        }
    }
    PROF_MARK(0);
#ifdef RSED_MEL_ESP_DSP
    dsps_fft2r_fc32(z, HALF);
    dsps_bit_rev2r_fc32(z, HALF);
#else
    fft_half(z);
#endif
    PROF_MARK(1);
    // Split the 512-point complex result Z into the 1024-point real FFT X, bins 0..511:
    // X[k] = E[k] + e^{-2 pi i k/N} O[k], E = (Z[k] + conj Z[N/2-k]) / 2, O = (Z[k] - conj Z[N/2-k]) / 2i
    // (computed as 2X without the halves; power = |2X|^2 / 4; only the bins the mel filters use)
    for (int k = 0; k < n_power_bins; k++) {
        const int kk = k ? HALF - k : 0;
        const float zr = z[2 * k], zi = z[2 * k + 1], cr = z[2 * kk], ci = -z[2 * kk + 1];
        const float er = zr + cr, ei = zi + ci;
        const float or_ = zi - ci, oi = cr - zr;  // 2 O = -i (Z - conj Z')
        const float xr = er + or_ * rf_re[k] - oi * rf_im[k];
        const float xi = ei + or_ * rf_im[k] + oi * rf_re[k];
        power[k] = 0.25f * (xr * xr + xi * xi);
    }
    PROF_MARK(2);
    for (int b = 0; b < RSED_N_MELS; b++) {
        const float* wb = rsed_mel_w + rsed_mel_off[b];
        const float* p = power + rsed_mel_start[b];
        float s = 0.f;
        for (int j = 0; j < rsed_mel_count[b]; j++) {
            s += wb[j] * p[j];
        }
        mel[b] = s;
    }
    PROF_MARK(3);
    for (int b = 0; b < RSED_N_MELS; b++) {
#ifdef RSED_BENCH_FRAME_MN06
        float power = fmaxf(mel[b], 1e-7f);
#else
        float power = mel[b] + 0.00001f;
#endif
        out[b * stride] = (fast_logf(power) + 4.5f) * 0.2f;
    }
    PROF_MARK(4);
}

void rsed_mel_compute(const int16_t* pcm, int n_samples, float* out)
{
    rsed_mel_init();
    const int frames = rsed_mel_frames(n_samples);
    for (int t = 0; t < frames; t++) {
        rsed_mel_frame(pcm, n_samples, t, out + t, frames);
    }
}
