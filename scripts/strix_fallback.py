"""Causal evidence fallback after missed primary decisions on SINS Node1."""
from dataclasses import replace
from pathlib import Path

import argparse

import numpy as np

from strix_site_experiment import HEADS, accumulated
from rsed.context.alerts import episode_starts
from rsed.hazard_eval import (choose_threshold_rule, episode_counts, event_hits, keep_hazards, kofn,
                              scores, stream_hours, tune_detector)
from rsed.hazard_head import LinearHead, apply_hybrid, hybrid_hazards
from rsed.hazard_mix import HazardWindows
from rsed.hazards import canonical_key, enabled_hazards
from rsed.memguard import start_memory_guard


def fallback_score(s, row, primary):
    """Only consecutive misses contribute; primary hits and new clips reset the history."""
    segment = np.cumsum(np.r_[True, row[1:] != row[:-1]] | primary)
    z = accumulated(np.where(primary, 0, s), segment)
    eligible = ~primary & np.r_[False, (~primary[:-1]) & (row[1:] == row[:-1])]
    return np.where(eligible, z, -np.inf)


def make_fallback(windows: int = 3, weights: str = "decay0.7", values: str = "prob"):
    """fallback_score with another memory: the last `windows` windows, weights "decay0.7" (1, 0.7, 0.49, ...) or "equal",
    values "prob" or "logit" (log-odds, clipped at +-13.8). (3, "decay0.7", "prob") is fallback_score.
    Strix 3.1 uses (3, "equal", "logit") (scripts/fallback_length_experiment.py)."""
    w = [0.7 ** k for k in range(windows)] if weights == "decay0.7" else [1.0] * windows
    assert weights in ("decay0.7", "equal") and values in ("prob", "logit")

    def score(s, row, primary):
        segment = np.cumsum(np.r_[True, row[1:] != row[:-1]] | primary)
        if values == "logit":
            c = np.clip(s, 1e-6, 1 - 1e-6)
            s = np.log(c / (1 - c)).astype(c.dtype)
        v = np.where(primary, 0, s)
        z = v.copy()
        for lag in range(1, windows):
            z[lag:] += w[lag] * v[:-lag] * (segment[lag:] == segment[:-lag])
        eligible = ~primary & np.r_[False, (~primary[:-1]) & (row[1:] == row[:-1])]
        return np.where(eligible, z, -np.inf)
    return score


def fallback_for(rule: dict | None):
    """The fallback of a frozen model: its "fallback_rule" {windows, weights, values}, or the original one."""
    return fallback_score if not rule else make_fallback(rule["windows"], rule["weights"], rule["values"])


def calibrate(primary, fallback, row, hours, budget):
    # +inf keeps every primary window active while sweeping the auxiliary threshold.
    candidates = np.r_[np.unique(fallback[np.isfinite(fallback)]), np.inf]
    counts = episode_counts(np.where(primary, np.inf, fallback), row, candidates)
    return candidates[np.flatnonzero(counts <= hours * budget)[0]]


def evaluate(model, shared_budget, calibration_hours=24):
    head = LinearHead.load(HEADS[model])
    hz = hybrid_hazards(enabled_hazards(), head, {k: {"source":"head"} for k in ("glass_break","scream","fire")})
    def load(part):
        hw = HazardWindows.load(f"cache/v6/hazards_{model}_{part}.npz")
        assert not hw.meta["errors"] and hw.meta["render_version"] == 4
        return apply_hybrid(hw, head)

    budget = 0.5 / len(hz)
    tm = keep_hazards(load("asc_8k_tune_mix_w2_h1"), [h.key for h in hz])
    ts = load("asc_8k_tune_stream_w2_h1")
    generic = {h.key:tune_detector(h, tm, ts, budget, "n-shots") for h in hz}
    del tm, ts
    cal = load(f"sins_8k_tune_stream_w2_h1_first{calibration_hours}h")
    if calibration_hours == 48:
        day1 = load("sins_8k_tune_stream_w2_h1_first24h")
        assert len(day1.rows) == 1440 and len(cal.rows) == 2880
        assert day1.rows == cal.rows[:len(day1.rows)]
        count = len(day1.row)
        np.testing.assert_array_equal(cal.row[:count], day1.row)
        np.testing.assert_array_equal(cal.start_s[:count], day1.start_s)
        # Use the original first-day logits in both calibration sets.
        cal.logits[:count] = day1.logits
        del day1
    bg = load("sins_8k_test_stream_w2_h1")
    mix = load("sins_8k_test_mix_w2_h1")
    assert max(r.bg_key for r in cal.rows) < min(r.bg_key for r in bg.rows + mix.rows)
    keys = np.array([canonical_key(r.hazard) for r in mix.rows])
    levels = np.array([r.ebr for r in mix.rows])
    hours = stream_hours(cal).sum()
    flags = np.zeros((2,len(bg.row)),bool)
    cal_flags = np.zeros(len(cal.row),bool)
    delays = np.full((2,len(keys)),np.nan)
    detail = []
    for h in hz:
        d = generic[h.key]
        rule = tuple(d["rule"])
        s,b,x = (scores(hw,d["classes"]) for hw in (cal,bg,mix))
        t = choose_threshold_rule(s,cal.row,hours,budget,rule)
        p,q,r = (kofn(v>=t,hw.row,rule) for v,hw in ((s,cal),(b,bg),(x,mix)))
        z = fallback_score(s,cal.row,p)
        u = calibrate(p if shared_budget else np.zeros_like(p),z,cal.row,hours,budget)
        joint = p | (z>=u)
        if shared_budget:
            assert episode_starts(joint,cal.row).sum() <= hours * budget
        cal_flags |= joint
        both = q | (fallback_score(b,bg.row,q)>=u)
        flags[0] |= q
        flags[1] |= both
        _,old = event_hits(x,t,mix,rule)
        match = replace(mix,offset=mix.offset+(rule[1]-1)*mix.meta["hop_seconds"])
        _,extra = event_hits(fallback_score(x,mix.row,r),u,match)
        new = np.fmin(old,extra)
        own = keys==h.key
        delays[:,own] = np.stack([old[own],new[own]])
        gained = own & np.isnan(old) & np.isfinite(new)
        med = f"{np.median(new[gained]):.2f}" if gained.any() else "—"
        bands = [int((gained & np.isin(levels,group)).sum()) for group in ([20,30],[6,10,12],[0])]
        fa = [int(episode_starts(a,bg.row).sum()) for a in (q,both)]
        detail.append(f"| {model.upper()} | {h.key} | {rule[0]}/{rule[1]} | {bands[0]} / {bands[1]} / {bands[2]} | {med} | {fa[0]} → {fa[1]} |")
    assert np.all(delays[1,np.isfinite(delays[0])] <= delays[0,np.isfinite(delays[0])])
    scored = np.isin(keys,[h.key for h in hz if h.recall_scored])
    summary = []
    for label,dt,active in zip(("Strix base", "Strix 1"),delays,flags):
        recalls = [np.isfinite(dt[scored & np.isin(levels,g)]).mean() for g in ([20,30],[6,10,12],[0])]
        n = int(episode_starts(active,bg.row).sum())
        summary.append(f"| {model.upper()} | {label} | "+' | '.join(f'{v:.1%}' for v in recalls)+f" | {n} | {n/stream_hours(bg).sum():.2f} |")
    if shared_budget:
        assert episode_starts(cal_flags,cal.row).sum() <= 0.5*hours
    rate = episode_starts(cal_flags, cal.row).sum() / hours
    return summary, detail, rate


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hours", type=int, choices=(24, 48), default=24)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    start_memory_guard(6000)
    output = [evaluate(model, True, args.hours) for model in HEADS]
    lines = ["# Strix base and Strix 1", "",
             f"Strix base uses the original alert rules. Strix 1 adds evidence accumulation as a fallback. The experiment uses frozen fp32 heads and the first {args.hours} hours of SINS for calibration, identical held-out mixtures and 13.58 background hours. Each original primary threshold and k-of-n rule stays active at every hop. A primary hit clears auxiliary history. After two consecutive primary misses in a clip, the auxiliary can alert using the last three missed windows with weights 1, 0.7 and 0.49. This is causal, including for 1-of-1 classes. No event label is available to the decision rule.", "",
             "Each auxiliary threshold is the lowest candidate that keeps the combined active-window episodes on calibration within the original per-hazard budget (0.5/h divided by nine). Both branches emit independent onset triggers. Event credit uses the earliest valid trigger from either branch with identical timing tolerance. Background episode counts follow the existing system metric, merging contiguous active windows across branches and classes. No refractory period suppresses a later primary trigger.", "",
             "| Backbone | Version | Loud | Mid | 0 dB | False alarms | FA/h |","|---|---|---:|---:|---:|---:|"]
    for summary,_,_ in output:
        lines.extend(summary)
    lines += ["","## Additional detected mixtures by hazard","",
              "Mid includes +12 dB for scream. Delay is measured from annotated onset to the end of the first matching window, for newly detected mixtures only. Fire contributes false alarms only to the system metrics.","",
              "| Backbone | Hazard | Primary k/n | Gains loud / mid / 0 dB | Median delay of rescued events (s) | FA primary → combined |","|---|---|---:|---:|---:|---:|"]
    for _,detail,_ in output:
        lines.extend(detail)
    lines += ["", "## Sensitivity to auxiliary calibration", "",
              "Same primary-first logic and reset conditions. Here the auxiliary alone may use the full per-hazard allowance, in addition to the frozen primary. The combined calibration rate is unconstrained. These are exploratory operating points.", "",
              "| Backbone | Version | Loud | Mid | 0 dB | False alarms | FA/h |","|---|---|---:|---:|---:|---:|"]
    extra = [evaluate(model, False, args.hours) for model in HEADS]
    for summary, _, _ in extra:
        lines.append(summary[1])
    lines += ["", "Combined calibration FA/h (shared / independent): " + ", ".join(
        f"{model.upper()} {base[2]:.2f} / {alt[2]:.2f}" for model, base, alt in zip(HEADS, output, extra)), "",
        "| Backbone | Hazard | Primary k/n | Gains loud / mid / 0 dB | Median delay of rescued events (s) | FA primary → combined |","|---|---|---:|---:|---:|---:|"]
    for _, details, _ in extra:
        lines.extend(details)
    lines+=["","One home and a previously used evaluation split. Reproduce with `OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 .venv/bin/python scripts/strix_fallback.py`."]
    if args.hours == 48:
        lines[0] = "# Strix 1 with 48 hours of SINS calibration"
        lines[2:2] = [
            "The 48-hour calibration contains the original 24-hour score stream followed by the second day. "
            "Both thresholds are recalibrated with the frozen weights and decision rules. The test split matches "
            "the [24-hour benchmark](strix_sins_fallback.md) and occurs after both calibration days.", "",
        ]
        lines[-1] = lines[-1].replace("scripts/strix_fallback.py", "scripts/strix_fallback.py --hours 48")
    suffix = "_48h" if args.hours == 48 else ""
    out = args.out or Path(f"research/benchmark_results/labelled_hazards/strix_sins_fallback{suffix}.md")
    out.write_text('\n'.join(lines)+'\n')
