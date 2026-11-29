// Laptop test driver for the C mel front end.
//   mel_cli <in.int16> <n_samples_per_window> <out.f32>
// Reads consecutive int16 windows and writes RSED_N_MELS x n_frames float32 per window.
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

#include "rsed_mel.h"
#include "rsed_mel_tables.h"

int main(int argc, char** argv)
{
    if (argc != 4) {
        fprintf(stderr, "usage: %s in.int16 n_samples out.f32\n", argv[0]);
        return 2;
    }
    const int n = atoi(argv[2]);
    const int frames = rsed_mel_frames(n);
    FILE* fi = fopen(argv[1], "rb");
    FILE* fo = fopen(argv[3], "wb");
    if (!fi || !fo) {
        perror("open");
        return 1;
    }
    int16_t* pcm = malloc(sizeof(int16_t) * n);
    float* mel = malloc(sizeof(float) * RSED_N_MELS * frames);
    int windows = 0;
    clock_t t0 = clock();
    while (fread(pcm, sizeof(int16_t), n, fi) == (size_t)n) {
        rsed_mel_compute(pcm, n, mel);
        fwrite(mel, sizeof(float), RSED_N_MELS * frames, fo);
        windows++;
    }
    double ms = 1000.0 * (clock() - t0) / CLOCKS_PER_SEC / (windows ? windows : 1);
    fprintf(stderr, "%d windows, %d frames each, %.3f ms per window\n", windows, frames, ms);
    fclose(fi);
    fclose(fo);
    free(pcm);
    free(mel);
    return 0;
}
