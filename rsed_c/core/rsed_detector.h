// Hazard detector: int8 model outputs -> hazard scores -> per-window decisions and alert onsets.
// A C port of the Generation 2 decision chain (scripts/strix_int8_board_benchmark.py evaluate()):
//
//   features  dequantised int8 outputs: pooled blocks (b5, b11, b13, b15) then the direct AudioSet logits
//   heads     z_k = sum_j ((x_j - mean_j) / std_j) W_jk + b_k            (float, rsed.detector.head.LinearHead)
//   score     hazard score = sigmoid(max of its columns): one head output or its AudioSet logits. AudioSet
//             scores come from a 256-entry table indexed by the int8 output (computed with numpy), so ties with
//             a threshold resolve exactly as in Python
//   primary   k-of-n: at least k of the last n windows (of the current stream) have score >= threshold
//   fallback  after two consecutive primary misses: score + 0.7 previous + 0.49 the one before, history
//             cleared at every primary hit (strix_fallback.fallback_score), fires when >= fallback threshold
//   alert     a window where any hazard fires, after a window where none fired (episode onset)
//
// Plain C99, no allocation. One rsed_detector_t per audio stream; call rsed_detector_reset() at a
// discontinuity (a new clip), which is what the benchmark's clip boundaries mean.
#pragma once

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define RSED_MAX_HAZARDS 12
#define RSED_MAX_COLUMNS 8
#define RSED_MAX_N 8
#define RSED_MAX_SEGMENTS 8

typedef struct {
    const char* name;
    int tflm_output;  // index of the model output tensor
    int length;       // values in this segment of the feature vector
    float scale;      // int8 dequantisation: (q - zero_point) * scale
    int zero_point;
} rsed_segment_t;

typedef struct {
    const char* key;
    int n_columns;
    int16_t columns[RSED_MAX_COLUMNS];  // >= 0: index into the direct logits; -1 - k: head output k
    uint8_t k, n;                       // k-of-n rule
    float primary_threshold;            // on the score (probability)
    float fallback_threshold;           // on the accumulated score
} rsed_hazard_t;

typedef struct {
    const char* name;
    int n_segments;
    rsed_segment_t segments[RSED_MAX_SEGMENTS];  // feature order: blocks, then the direct logits (last)
    int n_features;                              // sum of segment lengths
    int n_direct;                                // length of the last (direct) segment
    int n_heads;
    const float* head_mean;  // [n_features]
    const float* head_std;   // [n_features]
    const float* head_w;     // [n_features * n_heads], row-major (feature, head)
    const float* head_b;     // [n_heads]
    int n_hazards;
    rsed_hazard_t hazards[RSED_MAX_HAZARDS];
    float fallback_weights[3];  // newest first: 1, 0.7, 0.49
    const float* direct_score_lut;  // [256]: score of a direct int8 value q at index q + 128
} rsed_detector_cfg_t;

typedef struct {
    uint8_t above[RSED_MAX_N];  // ring of the last n "score >= threshold" bits
    uint8_t pos, count;
    uint8_t prev_primary, have_prev;
    float v1, v2;  // fallback history: values of the previous two windows of the current segment
} rsed_hazard_state_t;

typedef struct {
    const rsed_detector_cfg_t* cfg;
    rsed_hazard_state_t h[RSED_MAX_HAZARDS];
    uint8_t prev_any;
} rsed_detector_t;

typedef struct {
    float score[RSED_MAX_HAZARDS];
    uint8_t primary[RSED_MAX_HAZARDS];
    uint8_t fallback[RSED_MAX_HAZARDS];
    uint8_t fired[RSED_MAX_HAZARDS];  // primary || fallback
    uint8_t any;                      // some hazard fired in this window
    uint8_t onset;                    // an alert episode starts at this window
} rsed_decision_t;

void rsed_detector_init(rsed_detector_t* d, const rsed_detector_cfg_t* cfg);
void rsed_detector_reset(rsed_detector_t* d);

// Dequantise the int8 model outputs (outputs[i] = data of TFLite output tensor i) into features.
void rsed_dequantise(const rsed_detector_cfg_t* cfg, const int8_t* const* outputs, float* features);

// One window: features (cfg->n_features floats) and the raw int8 direct logits -> decision.
// Updates the stream state. Build with -ffp-contract=off so sums round like Python.
void rsed_detector_step(rsed_detector_t* d, const float* features, const int8_t* direct_q, rsed_decision_t* out);

#ifdef __cplusplus
}
#endif
