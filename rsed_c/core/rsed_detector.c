#include "rsed_detector.h"

#include <math.h>
#include <string.h>

void rsed_detector_reset(rsed_detector_t* d)
{
    memset(d->h, 0, sizeof d->h);
    d->prev_any = 0;
}

void rsed_detector_init(rsed_detector_t* d, const rsed_detector_cfg_t* cfg)
{
    d->cfg = cfg;
    rsed_detector_reset(d);
}

void rsed_dequantise(const rsed_detector_cfg_t* cfg, const int8_t* const* outputs, float* features)
{
    int off = 0;
    for (int s = 0; s < cfg->n_segments; s++) {
        const rsed_segment_t* g = &cfg->segments[s];
        const int8_t* q = outputs[g->tflm_output];
        for (int i = 0; i < g->length; i++) {
            features[off + i] = (float)(q[i] - g->zero_point) * g->scale;
        }
        off += g->length;
    }
}

static float sigmoidf(float x)
{
    return 1.0f / (1.0f + expf(-x));
}

void rsed_detector_step(rsed_detector_t* d, const float* x, const int8_t* direct_q, rsed_decision_t* out)
{
    const rsed_detector_cfg_t* c = d->cfg;
    float z[RSED_MAX_HAZARDS];
    for (int k = 0; k < c->n_heads; k++) {
        z[k] = 0.f;
    }
    for (int j = 0; j < c->n_features; j++) {  // heads: standardise, then the linear layer
        const float v = (x[j] - c->head_mean[j]) / c->head_std[j];
        const float* w = c->head_w + j * c->n_heads;
        for (int k = 0; k < c->n_heads; k++) {
            z[k] += v * w[k];
        }
    }
    for (int k = 0; k < c->n_heads; k++) {
        z[k] += c->head_b[k];
    }
    out->any = 0;
    for (int i = 0; i < c->n_hazards; i++) {
        const rsed_hazard_t* hz = &c->hazards[i];
        rsed_hazard_state_t* s = &d->h[i];
        float score;
        if (hz->columns[0] < 0) {  // head output (one column)
            score = sigmoidf(z[-1 - hz->columns[0]]);
        } else {  // AudioSet columns: max int8 value, then the table
            int qmax = -128;
            for (int j = 0; j < hz->n_columns; j++) {
                const int q = direct_q[hz->columns[j]];
                qmax = q > qmax ? q : qmax;
            }
            score = c->direct_score_lut[qmax + 128];
        }

        // primary: k of the last n windows above the threshold
        s->above[s->pos] = score >= hz->primary_threshold;
        s->pos = (uint8_t)((s->pos + 1) % hz->n);
        if (s->count < hz->n) {
            s->count++;
        }
        int hits = 0;
        for (int j = 0; j < s->count; j++) {
            hits += s->above[j];
        }
        const uint8_t primary = hits >= hz->k;

        // fallback: only after two consecutive primary misses; history restarts at a primary hit
        uint8_t fallback = 0;
        if (primary) {
            s->v1 = 0.f;
            s->v2 = 0.f;
        } else {
            const float acc = c->fallback_weights[0] * score + c->fallback_weights[1] * s->v1 +
                              c->fallback_weights[2] * s->v2;
            fallback = s->have_prev && !s->prev_primary && acc >= hz->fallback_threshold;
            s->v2 = s->v1;
            s->v1 = score;
        }
        s->prev_primary = primary;
        s->have_prev = 1;

        out->score[i] = score;
        out->primary[i] = primary;
        out->fallback[i] = fallback;
        out->fired[i] = primary || fallback;
        out->any |= out->fired[i];
    }
    out->onset = out->any && !d->prev_any;
    d->prev_any = out->any;
}
