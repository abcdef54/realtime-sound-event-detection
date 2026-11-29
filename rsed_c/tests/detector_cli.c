// Laptop test driver for the C detector.
//   detector_cli <in.bin> <out.bin>     (compiled with -DRSED_MODEL_HEADER='"models/strix_2.h"' -DRSED_CFG=rsed_cfg_strix_2)
// in:  int32 n_windows, int32 n_features, then per window: int32 stream id, int8 features[n_features]
//      (feature order: segments as in the config, i.e. blocks then direct logits)
// out: per window: float score[H], uint8 fired[H], uint8 primary[H], uint8 fallback[H], uint8 onset
// The detector is reset whenever the stream id changes (a new clip).
#include <stdio.h>
#include <stdlib.h>

#include RSED_MODEL_HEADER

int main(int argc, char** argv)
{
    if (argc != 3) {
        fprintf(stderr, "usage: %s in.bin out.bin\n", argv[0]);
        return 2;
    }
    const rsed_detector_cfg_t* cfg = &RSED_CFG;
    FILE* fi = fopen(argv[1], "rb");
    FILE* fo = fopen(argv[2], "wb");
    int32_t n, nf;
    if (!fi || !fo || fread(&n, 4, 1, fi) != 1 || fread(&nf, 4, 1, fi) != 1 || nf != cfg->n_features) {
        fprintf(stderr, "bad input\n");
        return 1;
    }
    int8_t* q = malloc(nf);
    float* x = malloc(sizeof(float) * nf);
    const int8_t* outputs[RSED_MAX_SEGMENTS];
    rsed_detector_t d;
    rsed_detector_init(&d, cfg);
    int32_t prev = -1;
    for (int32_t w = 0; w < n; w++) {
        int32_t id;
        if (fread(&id, 4, 1, fi) != 1 || fread(q, 1, nf, fi) != (size_t)nf) {
            fprintf(stderr, "short input at window %d\n", w);
            return 1;
        }
        if (id != prev) {
            rsed_detector_reset(&d);
            prev = id;
        }
        int off = 0;  // the test input is in feature order: point each tensor at its segment
        for (int s = 0; s < cfg->n_segments; s++) {
            outputs[cfg->segments[s].tflm_output] = q + off;
            off += cfg->segments[s].length;
        }
        rsed_dequantise(cfg, outputs, x);
        rsed_decision_t r;
        rsed_detector_step(&d, x, q + cfg->n_features - cfg->n_direct, &r);
        fwrite(r.score, sizeof(float), cfg->n_hazards, fo);
        fwrite(r.fired, 1, cfg->n_hazards, fo);
        fwrite(r.primary, 1, cfg->n_hazards, fo);
        fwrite(r.fallback, 1, cfg->n_hazards, fo);
        fwrite(&r.onset, 1, 1, fo);
    }
    fclose(fi);
    fclose(fo);
    return 0;
}
