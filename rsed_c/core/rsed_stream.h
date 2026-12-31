// From live audio to the INT8 features of each window, without the audio or the spectrum of a whole window in memory.
//
// Audio arrives in blocks of 10 ms. Each block completes one frame of the spectrum, and the network takes it at once. The
// features equal those of a full computation on the last two seconds: rsed_mel_compute, the input scale of the model and
// TensorFlow Lite Micro. Plain C99, no allocation, no platform code.
#pragma once
#include "rsed_net.h"

#ifdef __cplusplus
extern "C" {
#endif

#define RSED_STREAM_BLOCK 320     // samples at 32 kHz
#define RSED_STREAM_WINDOW 200    // blocks
#define RSED_STREAM_HOP 100

typedef struct {
    rsed_net_t net;
    int blocks;                              // since the start of the stream. Later it repeats the numbers of one hop
    int16_t audio[4 * RSED_STREAM_BLOCK];    // the last 40 ms
    uint32_t (*clock)(void);                 // optional: with a clock, mel_time adds up the time of the spectrum
    uint32_t mel_time;
} rsed_stream_t;

// `rows` and `arena` as for rsed_net_open. Returns 0 when the network file does not fit this version.
int rsed_stream_open(rsed_stream_t* s, const void* file, uint8_t* rows, uint8_t* arena);

// The next block starts a new stream.
void rsed_stream_reset(rsed_stream_t* s);

// Returns 1 when the block completes a window. Read the outputs with rsed_net_output(&s->net, ...) before the next block.
int rsed_stream_block(rsed_stream_t* s, const int16_t* block);

// Frame t of a clip as input of the network
void rsed_stream_frame(const rsed_net_t* net, const int16_t* pcm, int n_samples, int t, uint8_t* out);

#ifdef __cplusplus
}
#endif
