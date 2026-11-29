// Log-mel front end, a C port of rsed.models.frontend.LogMelFrontend (EfficientAT, eval mode).
//
//   16-bit PCM at 32 kHz -> x = pcm / 32768
//   pre-emphasis   p[n] = x[n+1] - 0.97 x[n]                      (length N - 1)
//   STFT           n_fft 1024, 800-sample symmetric Hann centred in the frame, hop 320,
//                  center=True with reflect padding of 512 samples on each side
//   power          re^2 + im^2, FFT bins 0..511 (the Nyquist bin has zero mel weight)
//   mel            128 Kaldi mel filters (0..15 kHz), constants in rsed_mel_tables.h
//   output         (log(mel + 1e-5) + 4.5) / 5
//
// Plain C99, no allocation, no platform code. Pre-emphasis and padding are computed per frame
// directly from the PCM buffer, so only one FFT buffer is needed.
#pragma once

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

// Number of mel frames for n_samples of audio (200 for a 2 s window).
int rsed_mel_frames(int n_samples);

// Precompute the FFT twiddles. Call once before rsed_mel_compute (idempotent).
void rsed_mel_init(void);

// pcm: n_samples int16 at 32 kHz (n_samples >= 2).
// out: RSED_N_MELS x rsed_mel_frames(n_samples) floats, mel-major (out[b * n_frames + t]),
//      the same layout as the model input (1, 128, n_frames, 1).
void rsed_mel_compute(const int16_t* pcm, int n_samples, float* out);

// The same for one frame t only: writes RSED_N_MELS floats to out[b * stride].
// Lets a streaming caller compute only the new frames.
void rsed_mel_frame(const int16_t* pcm, int n_samples, int t, float* out, int stride);

// Optional profiling: with a clock set (any monotonically increasing counter, e.g. CPU cycles),
// rsed_mel_frame adds the time of each stage to prof[0..4]:
// 0 window + pre-emphasis, 1 complex FFT, 2 real-FFT split + power, 3 mel filters, 4 log.
void rsed_mel_set_profiler(uint32_t (*clock)(void), uint64_t prof[5]);

#ifdef __cplusplus
}
#endif
