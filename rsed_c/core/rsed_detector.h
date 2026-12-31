// Hazard detector: the int8 feature-model outputs of one window -> hazard scores -> per-site decisions.
// The C port of rsed.detector (src/rsed/detector), configured by a header generated from a detector bundle
// (rsed_c/host/gen_detector.py):
//
//   features  dequantised int8 outputs, (q - zero_point) * scale: main (pooled blocks, then the direct AudioSet
//             logits) followed by the extra one-value outputs (crying-like AudioSet logits)
//   heads     z_k = sum_j ((x_j - mean_j) / std_j) W_jk + b_k  (float, rsed.detector.head.LinearHead); a context head
//             reads [inputs_t, mean of the inputs over the last k windows of the stream] (the mean of two float32
//             values in double equals the Python prefix-sum mean on every window of every build part)
//   sources   head: sigmoid of one head output; calibrated OR: max over parts of (max of the part's direct logits
//             - the site's offset), as a 256-entry table per site and part (bit-identical to numpy)
//   primary   k-of-n: at least k of the last n windows of the stream have score >= the site's primary threshold
//   fallback  after two consecutive primary misses: the sum of the values (probabilities or clipped log-odds) of the
//             last `fallback_windows` windows of the current segment, weighted, >= the site's fallback threshold;
//             a primary hit starts a new segment
//   alert     a window where any hazard fires, after a window where none fired (episode onset; before relabelling)
//   relabel   a window where `rename` fires and the `to` score >= theta is reported as `to` only
// Every site (kind of place: thresholds and source parameters) is decided on every window, each with its own state.
//
// Plain C99, no allocation. One rsed_detector_t per audio stream; rsed_detector_reset() at a discontinuity.
// Build rsed_detector.c with -ffp-contract=off so sums round like Python.
#pragma once
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define RSED_MAX_HAZARDS 12
#define RSED_MAX_SEGMENTS 12
#define RSED_MAX_HEADS 4
#define RSED_MAX_PARTS 4
#define RSED_MAX_COLUMNS 8
#define RSED_MAX_N 8
#define RSED_MAX_FALLBACK 8
#define RSED_MAX_SITES 4
#define RSED_MAX_RELABEL 4
#define RSED_MAX_CONTEXT 4
#define RSED_MAX_EARLY_HISTORY 8
#define RSED_MAX_FEATURES 272

typedef struct {
    const char* name;
    int tflm_output;  // index of the model output tensor
    int length;       // values in this segment of the feature vector
    float scale;      // int8 dequantisation: (q - zero_point) * scale
    int zero_point;
} rsed_segment_t;

typedef struct {
    int n_inputs;         // features read (main, or main + extra); doubled by a context
    int n_outputs;
    int with_extra;       // inputs = main features followed by the extra outputs
    int context_windows;  // 1: the window only; k > 1: [inputs, mean of the inputs over the last k windows]
    const float* mean;    // [n_in] with n_in = n_inputs * (context_windows > 1 ? 2 : 1)
    const float* std;     // [n_in]
    const float* weight;  // [n_in * n_outputs], row-major (input, output)
    const float* bias;    // [n_outputs]
} rsed_head_t;

enum { RSED_SOURCE_HEAD = 0, RSED_SOURCE_CALIBRATED_OR = 1 };

typedef struct {
    const char* key;
    uint8_t source;                                          // RSED_SOURCE_*
    uint8_t head, output;                                    // head source: head index and its output
    uint8_t n_parts;                                         // calibrated OR: parts
    uint8_t part_columns_n[RSED_MAX_PARTS];
    int16_t part_columns[RSED_MAX_PARTS][RSED_MAX_COLUMNS];  // indices into the direct logits
    uint8_t k, n;                                            // k-of-n rule
} rsed_hazard_t;

typedef struct {
    const char* name;
    float primary_threshold[RSED_MAX_HAZARDS];   // on the score (probability)
    float fallback_threshold[RSED_MAX_HAZARDS];  // on the fallback sum
    // calibrated OR of hazard i: or_logit[i] / or_score[i] = [part][256] logit and score of every direct int8 value
    // (index q + 128) with the site's offset of the part; NULL for other sources
    const float* or_logit[RSED_MAX_HAZARDS];
    const float* or_score[RSED_MAX_HAZARDS];
    float head_shift[RSED_MAX_HAZARDS];  // per-site logit correction before sigmoid and early alerts
} rsed_site_t;

typedef struct {
    uint8_t rename, to;  // hazard indices
    float theta;
} rsed_relabel_t;

typedef struct {
    int early_enabled;
    int history_windows;
    float early_threshold;    // raw logit plus the weighted history correction
    float history_weights[3]; // rise from mean, previous peak minus current, positive fraction
} rsed_early_alert_t;

typedef struct {
    const char* name;
    const char* bundle_sha256;         // sha256 of the bundle's spec.json
    const char* feature_model_sha256;  // the int8 feature model the detector reads
    int n_segments;                    // main segments (blocks..., direct) then the extra outputs
    rsed_segment_t segments[RSED_MAX_SEGMENTS];
    int n_main, n_extra;               // features
    int n_direct;                      // the direct logits: the last n_direct main features
    int direct_segment;                // segment index of the direct logits
    int n_heads;
    rsed_head_t heads[RSED_MAX_HEADS];
    int n_hazards;
    rsed_hazard_t hazards[RSED_MAX_HAZARDS];
    int fallback_windows;
    float fallback_weights[RSED_MAX_FALLBACK];  // newest first
    int fallback_logit;                         // 1: clipped log-odds of the scores, 0: the scores
    int n_relabel;
    rsed_relabel_t relabel[RSED_MAX_RELABEL];
    int n_sites;
    rsed_site_t sites[RSED_MAX_SITES];
    const rsed_early_alert_t (*early_alerts)[RSED_MAX_HAZARDS];
} rsed_detector_cfg_t;

typedef struct {
    uint8_t above[RSED_MAX_N];  // ring of the last n "score >= threshold" bits
    uint8_t pos, count;
    uint8_t prev_primary, have_prev;
    float hist[RSED_MAX_FALLBACK];  // fallback values of the previous windows of the current segment, newest first
    float early_history[RSED_MAX_EARLY_HISTORY];
    uint8_t n_early;
} rsed_hazard_state_t;

typedef struct {
    rsed_hazard_state_t h[RSED_MAX_HAZARDS];
    uint8_t prev_any;
} rsed_site_state_t;

typedef struct {
    const rsed_detector_cfg_t* cfg;
    rsed_site_state_t site[RSED_MAX_SITES];
    int8_t features[RSED_MAX_CONTEXT][RSED_MAX_FEATURES];  // int8 features of this window and the previous ones, newest first
    int n_context;                                         // previous windows in `features`
} rsed_detector_t;

typedef struct {
    float score[RSED_MAX_HAZARDS];
    uint8_t primary[RSED_MAX_HAZARDS];   // k-of-n
    uint8_t fallback[RSED_MAX_HAZARDS];  // fallback alone
    uint8_t fired[RSED_MAX_HAZARDS];     // primary or fallback, after relabelling
    uint8_t any;                         // some hazard fired in this window
    uint8_t onset;                       // an alert episode starts at this window
} rsed_decision_t;

void rsed_detector_init(rsed_detector_t* d, const rsed_detector_cfg_t* cfg);
void rsed_detector_reset(rsed_detector_t* d);

// One window: outputs[i] = int8 data of the model's output tensor i. Writes cfg->n_sites decisions (one per site)
// and updates the stream state.
void rsed_detector_step(rsed_detector_t* d, const int8_t* const* outputs, rsed_decision_t* out);

#ifdef __cplusplus
}
#endif
