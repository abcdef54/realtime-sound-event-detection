#include "rsed_stream.h"

#include <math.h>
#include <string.h>

#include "rsed_mel.h"

enum { BLOCK = RSED_STREAM_BLOCK, WINDOW = RSED_STREAM_WINDOW, HOP = RSED_STREAM_HOP, BINS = 128 };

int rsed_stream_open(rsed_stream_t* s, const void* file, uint8_t* rows, uint8_t* arena)
{
    memset(s, 0, sizeof *s);
    rsed_mel_init();
    return rsed_net_open(&s->net, file, rows, arena);
}

void rsed_stream_reset(rsed_stream_t* s)
{
    rsed_net_reset(&s->net);
    s->blocks = 0;
}

void rsed_stream_frame(const rsed_net_t* net, const int16_t* pcm, int n_samples, int t, uint8_t* out)
{
    float mel[BINS];
    rsed_mel_frame(pcm, n_samples, t, mel, 1);
    for (int b = 0; b < BINS; b++) {
        const long v = lrintf(mel[b] / net->file->scale) + net->file->zero;
        out[b] = (uint8_t)(v < 0 ? 0 : v > 255 ? 255 : v);
    }
}

static void timed_frame(rsed_stream_t* s, const int16_t* pcm, int n_samples, int t, uint8_t* out)
{
    const uint32_t start = s->clock ? s->clock() : 0;
    rsed_stream_frame(&s->net, pcm, n_samples, t, out);
    if (s->clock) s->mel_time += s->clock() - start;
}

// A frame covers 800 samples around its place, so frame t of the stream is ready after block t + 2. It lies inside the
// last four blocks like frame 2 of a clip that has their length. The first two frames of a window and its last frame
// contain reflected audio. The same frames of a clip of three blocks contain the same samples.
int rsed_stream_block(rsed_stream_t* s, const int16_t* block)
{
    uint8_t frame[BINS];
    memmove(s->audio, s->audio + BLOCK, 3 * BLOCK * sizeof(int16_t));
    memcpy(s->audio + 3 * BLOCK, block, BLOCK * sizeof(int16_t));
    const int16_t* last3 = s->audio + BLOCK;
    const int n = ++s->blocks;
    if (n == 2) {  // The first two frames of a stream have no audio before them. No window reads them.
        memset(frame, s->net.file->zero, sizeof frame);
        rsed_net_frame(&s->net, frame);
        return 0;
    }
    if (n < 2) return 0;
    if (n == 3) {
        memset(frame, s->net.file->zero, sizeof frame);
    } else {
        timed_frame(s, s->audio, 4 * BLOCK, 2, frame);
    }
    rsed_net_frame(&s->net, frame);
    if (n % HOP == 3) {  // three blocks after the start of a window
        rsed_net_start(&s->net);
        for (int t = 0; t < 2; t++) {
            timed_frame(s, last3, 3 * BLOCK, t, frame);
            rsed_net_edge(&s->net, frame);
        }
    }
    if (n < WINDOW || n % HOP) return 0;
    timed_frame(s, last3, 3 * BLOCK, 2, frame);
    rsed_net_finish(&s->net, frame);
    if (n == WINDOW + HOP) s->blocks = WINDOW;
    return 1;
}
