// The spectrum of one frame as bytes for the network, for chips. It equals rsed_mel_frame of an ESP32-S3 with esp-dsp, but
// takes less than half of the time and needs no tables in RAM. Every operation rounds in the same order on every machine.
#pragma once
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    float limit[257];    // limit[v]: the smallest power of a band whose byte is at least v. limit[256]: infinity
    uint8_t guess[256];  // the byte for the smallest power whose float starts with these bits
} rsed_spectrum_t;

// `scale` and `zero`: the input of the network
void rsed_spectrum_open(rsed_spectrum_t* s, float scale, int zero);

// Frame `t` of a clip, one every 320 samples: 128 bytes
void rsed_spectrum_frame(const rsed_spectrum_t* s, const int16_t* pcm, int n_samples, int t, uint8_t* out);

#ifdef __cplusplus
}
#endif
