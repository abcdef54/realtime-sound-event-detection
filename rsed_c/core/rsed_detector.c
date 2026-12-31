#include "rsed_detector.h"

#include <math.h>
#include <string.h>

void rsed_detector_reset(rsed_detector_t* d)
{
    memset(d->site, 0, sizeof d->site);
    d->n_context = 0;
}

void rsed_detector_init(rsed_detector_t* d, const rsed_detector_cfg_t* cfg)
{
    d->cfg = cfg;
    rsed_detector_reset(d);
}

static float sigmoidf(float x)
{
    return 1.0f / (1.0f + expf(-x));
}

static float dequantise(const rsed_segment_t* g, int8_t q)
{
    return ((float)q - (float)g->zero_point) * g->scale;
}

static void head_logits(const rsed_detector_t* d, const rsed_head_t* h, float* z)
{
    const int k = h->context_windows > 1 ? h->context_windows : 1;
    const int previous = d->n_context < k - 1 ? d->n_context : k - 1;  // fewer at the start of the stream
    for (int o = 0; o < h->n_outputs; o++) {
        z[o] = 0.f;
    }
    int at = 0;  // the input: first the features of this window, then with a context the mean of each over the windows
    for (int part = 0; part < (k > 1 ? 2 : 1); part++) {
        const rsed_segment_t* g = d->cfg->segments;
        for (int j = 0, end = g->length; j < h->n_inputs; j++, at++) {
            while (j == end) {
                end += (++g)->length;
            }
            float x = dequantise(g, d->features[0][j]);
            if (part) {
                double sum = x;
                for (int r = 1; r <= previous; r++) {
                    sum += dequantise(g, d->features[r][j]);
                }
                x = (float)(sum / (previous + 1));
            }
            const float v = (x - h->mean[at]) / h->std[at];  // standardise, then the linear layer
            const float* w = h->weight + at * h->n_outputs;
            for (int o = 0; o < h->n_outputs; o++) {
                z[o] += v * w[o];
            }
        }
    }
    for (int o = 0; o < h->n_outputs; o++) {
        z[o] += h->bias[o];
    }
}

static float fallback_value(const rsed_detector_cfg_t* c, float s)
{
    if (!c->fallback_logit) {
        return s;
    }
    const float lo = (float)1e-6, hi = (float)(1.0 - 1e-6);
    const float p = s < lo ? lo : (s > hi ? hi : s);
    return logf(p / (1.0f - p));
}

static uint8_t early_alert(const rsed_early_alert_t* policy, rsed_hazard_state_t* state, float z)
{
    if (!policy || !policy->early_enabled) {
        return 0;
    }
    float value = z;
    if (state->n_early) {
        float sum = 0.f, peak = -INFINITY;
        int positive = 0;
        for (int i = 0; i < state->n_early; i++) {
            const float prior = state->early_history[i];
            sum += prior;
            peak = prior > peak ? prior : peak;
            positive += prior >= 0.f;
        }
        const float change = (float)((double)z - (double)sum / state->n_early);
        const float persistence = (float)((double)positive / state->n_early);
        value += (change * policy->history_weights[0] + (peak - z) * policy->history_weights[1])
                 + persistence * policy->history_weights[2];
    }
    if (policy->history_windows) {
        const int last = state->n_early < policy->history_windows ? state->n_early++ : policy->history_windows - 1;
        for (int i = last; i > 0; i--) {
            state->early_history[i] = state->early_history[i - 1];
        }
        state->early_history[0] = z;
    }
    return value > policy->early_threshold;
}

static void decide_site(rsed_detector_t* d, int si,
                        float z[RSED_MAX_HEADS][RSED_MAX_HAZARDS], const int8_t* direct_q, rsed_decision_t* out)
{
    const rsed_detector_cfg_t* c = d->cfg;
    const rsed_site_t* site = &c->sites[si];
    rsed_site_state_t* st = &d->site[si];
    out->any = 0;
    for (int i = 0; i < c->n_hazards; i++) {
        const rsed_hazard_t* hz = &c->hazards[i];
        rsed_hazard_state_t* s = &st->h[i];
        const rsed_early_alert_t* policy = c->early_alerts ? &c->early_alerts[si][i] : NULL;
        float score = 0.f;
        float raw = 0.f;
        if (hz->source == RSED_SOURCE_HEAD) {
            raw = z[hz->head][hz->output] + site->head_shift[i];
            score = sigmoidf(raw);
        }
        if (hz->source == RSED_SOURCE_CALIBRATED_OR) {  // the part with the highest calibrated logit
            float best = -INFINITY;
            for (int p = 0; p < hz->n_parts; p++) {
                int qmax = -128;
                for (int j = 0; j < hz->part_columns_n[p]; j++) {
                    const int q = direct_q[hz->part_columns[p][j]];
                    qmax = q > qmax ? q : qmax;
                }
                const float l = site->or_logit[i][p * 256 + qmax + 128];
                if (l > best) {
                    best = l;
                    score = site->or_score[i][p * 256 + qmax + 128];
                }
            }
            raw = best;
        }

        // primary: k of the last n windows at or above the threshold
        s->above[s->pos] = score >= site->primary_threshold[i];
        s->pos = (uint8_t)((s->pos + 1) % hz->n);
        if (s->count < hz->n) {
            s->count++;
        }
        int hits = 0;
        for (int j = 0; j < s->count; j++) {
            hits += s->above[j];
        }
        const uint8_t primary = hits >= hz->k;

        // fallback: only after two consecutive primary misses; a primary hit starts a new segment
        uint8_t fallback = 0;
        if (primary) {
            memset(s->hist, 0, sizeof s->hist);
        } else {
            const float v = fallback_value(c, score);
            float acc = v;
            for (int lag = 1; lag < c->fallback_windows; lag++) {
                acc += c->fallback_weights[lag] * s->hist[lag - 1];
            }
            fallback = s->have_prev && !s->prev_primary && acc >= site->fallback_threshold[i];
            for (int lag = c->fallback_windows - 2; lag > 0; lag--) {
                s->hist[lag] = s->hist[lag - 1];
            }
            s->hist[0] = v;
        }
        s->prev_primary = primary;
        s->have_prev = 1;

        out->score[i] = score;
        out->primary[i] = primary;
        out->fallback[i] = fallback;
        const uint8_t early = early_alert(policy, s, raw);
        out->fired[i] = primary || fallback || early;
        out->any |= out->fired[i];
    }
    out->onset = out->any && !st->prev_any;  // relabelling moves a decision between hazards, never removes one
    st->prev_any = out->any;
    for (int r = 0; r < c->n_relabel; r++) {
        const rsed_relabel_t* rl = &c->relabel[r];
        if (out->fired[rl->rename] && out->score[rl->to] >= rl->theta) {
            out->fired[rl->rename] = 0;
            out->fired[rl->to] = 1;
        }
    }
}

void rsed_detector_step(rsed_detector_t* d, const int8_t* const* outputs, rsed_decision_t* out)
{
    const rsed_detector_cfg_t* c = d->cfg;
    const int n = c->n_main + c->n_extra;
    for (int s = 0, at = 0; s < c->n_segments; at += c->segments[s++].length) {
        memcpy(d->features[0] + at, outputs[c->segments[s].tflm_output], c->segments[s].length);
    }
    float z[RSED_MAX_HEADS][RSED_MAX_HAZARDS];
    for (int h = 0; h < c->n_heads; h++) {
        head_logits(d, &c->heads[h], z[h]);
    }
    const int8_t* direct_q = outputs[c->segments[c->direct_segment].tflm_output];
    for (int si = 0; si < c->n_sites; si++) {
        decide_site(d, si, z, direct_q, &out[si]);
    }
    // the window's features become context for the next windows
    for (int r = RSED_MAX_CONTEXT - 1; r > 0; r--) {
        memcpy(d->features[r], d->features[r - 1], n);
    }
    if (d->n_context < RSED_MAX_CONTEXT - 1) {
        d->n_context++;
    }
}
