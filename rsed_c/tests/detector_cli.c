// Laptop driver of the C detector (rsed_c/host/cdetector.py builds and runs it).
//   detector_cli <in.bin> <out.bin>   (compiled with -DRSED_MODEL_HEADER='"models/strix_3_2.h"' -DRSED_CFG=rsed_cfg_strix_3_2)
// in:  int32 n_windows, int32 n_features, then per window: int32 stream id, int8 features[n_features]
//      (feature order: the config's segments, i.e. main outputs then extra outputs)
// out: per window and site: float score[H], uint8 primary[H], uint8 fallback[H], uint8 fired[H], uint8 onset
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
    if (!fi || !fo) {
        fprintf(stderr, "cannot open files\n");
        return 2;
    }
    int32_t n, nf;
    if (fread(&n, 4, 1, fi) != 1 || fread(&nf, 4, 1, fi) != 1 || nf != cfg->n_main + cfg->n_extra) {
        fprintf(stderr, "bad input header (features %d, config %d)\n", (int)nf, cfg->n_main + cfg->n_extra);
        return 2;
    }
    int8_t* feat = malloc(nf);
    const int8_t* outputs[RSED_MAX_SEGMENTS] = {0};
    int off = 0;
    for (int s = 0; s < cfg->n_segments; s++) {
        outputs[cfg->segments[s].tflm_output] = feat + off;
        off += cfg->segments[s].length;
    }
    static rsed_detector_t det;
    rsed_detector_init(&det, cfg);
    rsed_decision_t r[RSED_MAX_SITES];
    int32_t prev = -1;
    const int H = cfg->n_hazards;
    for (int32_t w = 0; w < n; w++) {
        int32_t id;
        if (fread(&id, 4, 1, fi) != 1 || fread(feat, 1, nf, fi) != (size_t)nf) {
            fprintf(stderr, "truncated input at window %d\n", (int)w);
            return 2;
        }
        if (id != prev) {
            rsed_detector_reset(&det);
            prev = id;
        }
        rsed_detector_step(&det, outputs, r);
        for (int s = 0; s < cfg->n_sites; s++) {
            fwrite(r[s].score, sizeof(float), H, fo);
            fwrite(r[s].primary, 1, H, fo);
            fwrite(r[s].fallback, 1, H, fo);
            fwrite(r[s].fired, 1, H, fo);
            fwrite(&r[s].onset, 1, 1, fo);
        }
    }
    fclose(fo);
    fclose(fi);
    free(feat);
    return 0;
}
