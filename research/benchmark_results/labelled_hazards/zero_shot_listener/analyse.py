"""Analysis phase of the zero-shot listener study (study.py analyse).

Per tagger and budget (1 and 2 false alarms per day per hazard):
  rules       one k-of-n rule per hazard, chosen on development data: CochlScene Train mixtures (event clips over
              Train backgrounds) with thresholds calibrated on the hospital-like device draw of CochlScene Train
  hospital    thresholds from each of the five 24 h CochlScene Train draws (the device draw is the headline);
              tests: real recordings, CochlScene Val (reviewed) and Test backgrounds, CochlScene Test mixtures
  home        thresholds from the first 24 h of SINS tune; tests: SINS Test background and mixtures, real recordings

The decision contrast was fixed before reading any test result (dymn20 rather than "the best large tagger", which
would pick the winner after the fact): dymn20 minus MN04, timely (<= 5 s) class-aware recall on the real recordings
with the hospital thresholds, adult crying excluded, at both budgets. MN04 minus MN01 is the known-gap control.
Intervals: paired bootstrap over source videos and over the five calibration draws.
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from types import SimpleNamespace
from urllib.parse import parse_qs, urlparse

import numpy as np

from rsed.build.splits import HOSPITAL_DRAW
from rsed.build.system import stream_hours
from rsed.detector import episode_starts
from rsed.detector.calibration import primary_threshold
from rsed.detector.decision import KofN
from rsed.detector.sources import CalibratedOr, sigmoid
from rsed.hazards import HAZARDS
from rsed.hazards.mixtures import HazardWindows
from rsed.reallife.evaluate import LAG_S, detection_delays, labelled_events
from rsed.reallife.verdicts import inferred
from rsed.recordings import RecordingStore
from rsed.recordings.document import episodes

from study import HERE, KEYS, LABEL_MAP, TAGGERS, WORK, hazard_of, save_json, tagger_file

BUDGETS = (1, 2)  # false alarms per day per hazard
RULES = ((1, 1), (2, 2), (2, 3), (3, 4))
HEADLINE = tuple(k for k in KEYS if k != "adult_cry")
CONTRASTS = {"primary": ("dymn20", "mn04"), "known_gap_control": ("mn04", "mn01")}
# mn10 was extracted but its logits rank the hazards below chance (see listener_check): the repository's MobileNetV3
# port matches the upstream code yet gives broken mn10 outputs, cause not found. It is left out of the analysis.
EXCLUDED = {"mn10": "logits rank events below background (AUC < 0.55 on every hazard); broken in this repository"}
ANALYSED = tuple(t for t in TAGGERS if t not in EXCLUDED)
BAR_POINTS = 5.0
N_BOOT = 10000


def _sources() -> dict[str, CalibratedOr]:
    by_key = {h.key: h for h in HAZARDS}
    out = {}
    for k in KEYS:
        parts = ((k, by_key[k].indices),) if k != "explosion" else (
            ("explosion", by_key["explosion"].indices), ("fireworks", by_key["fireworks"].indices))
        out[k] = CalibratedOr(tuple(n for n, _ in parts), tuple(tuple(c) for _, c in parts))
    return out


SOURCES = _sources()


# ---------------------------------------------------------------------------------------------- scored parts
@dataclass
class Part:
    hw: HazardWindows  # without logits
    raw: dict[str, np.ndarray]  # hazard -> (W, parts) float32 logits
    sources: dict[str, CalibratedOr] = field(default_factory=lambda: SOURCES)  # how each hazard's raw becomes a score

    @property
    def row(self) -> np.ndarray:
        return self.hw.row

    @classmethod
    def of(cls, hw: HazardWindows) -> "Part":
        raw = {k: np.column_stack([hw.logits[:, list(c)].astype(np.float32).max(1) for c in s.part_classes])
               for k, s in SOURCES.items()}
        hw.logits = np.zeros((len(hw.row), 0), np.float16)
        return cls(hw, raw)

    def select(self, keep_rows: np.ndarray) -> "Part":
        w = np.asarray(keep_rows, bool)[self.hw.row]
        return Part(self.hw.select_rows(keep_rows), {k: v[w] for k, v in self.raw.items()}, self.sources)


def load_part(tagger: str, name: str) -> Part:
    return Part.of(HazardWindows.load(tagger_file(tagger, name)))


@dataclass
class Calibration:
    params: dict[str, dict]
    thresholds: dict[str, float]


def budget_per_hour(bg: Part, budget_day: float) -> float:
    """The budget as a count on the calibration stream: round(budget_day x its days) episodes per hazard. The
    streams are slightly under 24 h (CochlScene draws 23.85 h, SINS 23.97 h), so budget_day / 24 per hour would
    allow one episode fewer than intended."""
    hours = stream_hours(bg.hw)
    return round(budget_day * hours / 24) / hours * (1 + 1e-9)


def calibrate_one(bg: Part, key: str, rule: KofN, budget_day: float) -> tuple[dict, float]:
    hours, b = stream_hours(bg.hw), budget_per_hour(bg, budget_day)
    params = bg.sources[key].site_params(bg.raw[key], bg.row, hours, b)
    return params, primary_threshold(score(bg, key, params), bg.row, hours, b, rule)


def score(part: Part, key: str, params: dict) -> np.ndarray:
    return sigmoid(np.asarray(part.sources[key].combine(part.raw[key], params), np.float32))


def calibrate(bg: Part, rules: dict[str, KofN], budget_day: float) -> Calibration:
    params, thresholds = {}, {}
    for k in KEYS:
        params[k], thresholds[k] = calibrate_one(bg, k, rules[k], budget_day)
    return Calibration(params, thresholds)


def decide(part: Part, cal: Calibration, rules: dict[str, KofN]) -> tuple[np.ndarray, np.ndarray]:
    """(scores, fired), both (W, H) in KEYS order."""
    p = np.column_stack([score(part, k, cal.params[k]) for k in KEYS])
    fired = np.column_stack([rules[k](p[:, j] >= cal.thresholds[k], part.row) for j, k in enumerate(KEYS)])
    return p, fired


# ---------------------------------------------------------------------------------------------- measures
def event_delays(hw: HazardWindows, active: np.ndarray) -> np.ndarray:
    """Per row: end of the first firing window minus the event onset (the window overlaps [onset, offset + 2 s])."""
    delta = hw.start_s + hw.meta["window_seconds"] - hw.onset[hw.row]
    eligible = active & (delta > 0) & (hw.start_s < hw.offset[hw.row] + LAG_S)
    delay = np.full(len(hw.rows), np.inf)
    np.minimum.at(delay, hw.row[eligible], delta[eligible])
    return delay


def metrics(delays) -> dict:
    d = np.asarray(delays, dtype=float)
    timely = d[d <= 5]
    return dict(events=len(d), hits_5s=int(len(timely)), hits_10s=int((d <= 10).sum()),
                recall_5s=float(len(timely) / len(d)) if len(d) else None,
                median_delay_5s=float(np.median(timely)) if len(timely) else None)


def background(part: Part, cal: Calibration, rules) -> dict:
    _, fired = decide(part, cal, rules)
    hours = stream_hours(part.hw)
    n = int(episode_starts(fired.any(1), part.row).sum())
    return dict(hours=hours, episodes=n, episodes_per_hour=n / hours,
                classes={k: int(episode_starts(fired[:, j], part.row).sum()) for j, k in enumerate(KEYS)})


def mixtures(groups: list[tuple[Part, set]], cal: Calibration, rules) -> dict:
    rows = []
    for g, allowed in groups:
        _, fired = decide(g, cal, rules)
        own = np.array([hazard_of(r) for r in g.hw.rows])
        ebr = np.array([r.ebr for r in g.hw.rows])
        for j, k in enumerate(KEYS):
            if k in allowed:
                m = own == k
                rows += list(zip([k] * int(m.sum()), ebr[m], event_delays(g.hw, fired[:, j])[m]))
    return dict(headline=metrics([d for k, _, d in rows if k in HEADLINE]),
                all=metrics([d for _, _, d in rows]),
                classes={k: metrics([d for c, _, d in rows if c == k]) for k in KEYS},
                ebr={str(e): metrics([d for c, x, d in rows if x == e and c in HEADLINE])
                     for e in sorted({x for _, x, _ in rows})})


# ---------------------------------------------------------------------------------------------- real recordings
def source_group(store: RecordingStore, slug: str) -> str:
    url = urlparse(store.meta(slug).get("youtube") or "")
    video = parse_qs(url.query).get("v", [url.path.rstrip("/").rsplit("/", 1)[-1]])[0]
    return video if len(video) == 11 else slug


def real_recordings(tagger: str, store: RecordingStore) -> list[SimpleNamespace]:
    z = np.load(tagger_file(tagger, "real"))
    logits, index = z["logits"], json.loads(str(z["index"]))
    recs = []
    for slug in sorted(index):
        a, b = index[slug]
        starts = store.window_starts(slug, 2, 1)
        assert len(starts) == b - a
        hw = HazardWindows(logits[a:b], np.zeros(b - a, np.int32), np.asarray(starts, np.float32),
                           np.full(1, np.nan, np.float32), np.full(1, np.nan, np.float32), [], {"window_seconds": 2.0})
        events = labelled_events(store.labels_of(slug), {"label_map": LABEL_MAP})
        recs.append(SimpleNamespace(slug=slug, part=Part.of(hw), starts=starts, events=events,
                                    seconds=store.meta(slug)["duration"], group=source_group(store, slug)))
    return recs


def real(recs: list[SimpleNamespace], cal: Calibration, rules) -> dict:
    """Per event: delay of the class-aware detection (alarm/siren and scream/adult crying count for each other when
    the labelled class scores >= 0.9 in the firing window); alert episodes judged from the labels."""
    delays, verdicts, seconds, false_by_rec = [], Counter(), 0.0, []
    for r in recs:
        p, fired = decide(r.part, cal, rules)
        doc = dict(hazards=list(KEYS), window_seconds=2, window_starts=r.starts,
                   decisions={"x": {"fired": fired}}, scores_by_set={"x": p})
        for e in r.events:
            d = detection_delays(doc, "x", e["hazard"], e["start"], e["end"])["aware"]
            delays.append(np.inf if d is None else d)
        d = SimpleNamespace(fired=fired, onset=episode_starts(fired.any(1), r.part.row), keys=list(KEYS))
        judged = Counter(inferred(ep, r.events) for ep in episodes(d, r.starts, 2.0))
        verdicts.update(judged)
        false_by_rec.append(judged["bad"])
        seconds += r.seconds
    hazards = [e["hazard"] for r in recs for e in r.events]
    hours = seconds / 3600
    return dict(delays=np.asarray(delays), hazards=np.asarray(hazards), false=np.asarray(false_by_rec), summary=dict(
        headline=metrics([d for d, k in zip(delays, hazards) if k in HEADLINE]), all=metrics(delays),
        classes={k: metrics([d for d, c in zip(delays, hazards) if c == k]) for k in sorted(set(hazards))},
        alerts=dict(hours=hours, episodes=sum(verdicts.values()), inferred_false=verdicts["bad"],
                    inferred_false_per_hour=verdicts["bad"] / hours, inferred_other_class=verdicts["other_class"])))


def bootstrap(a: np.ndarray, b: np.ndarray, groups: np.ndarray, weight: np.ndarray, scale: float = 100,
              seed: int = 0) -> list[float]:
    """95 % interval of sum(a - b) / sum(weight) * scale over the units (events or recordings) of the source videos.
    a, b: (draws, units). Each replicate resamples source videos with replacement and one of the calibration draws,
    the same for both taggers. Recall: a, b timely hits, weight 1 per event, scale 100 (points). False alarms:
    a, b inferred false alerts per recording, weight its hours, scale 1 (per hour)."""
    ids, g = np.unique(groups, return_inverse=True)
    diff = np.zeros((len(ids), a.shape[0]))
    for d in range(a.shape[0]):
        np.add.at(diff[:, d], g, a[d].astype(float) - b[d].astype(float))
    w = np.bincount(g, weights=weight, minlength=len(ids))
    rng = np.random.default_rng(seed)
    idx = rng.integers(len(ids), size=(N_BOOT, len(ids)))
    draw = rng.integers(a.shape[0], size=N_BOOT)
    return np.percentile(scale * diff[idx, draw[:, None]].sum(1) / w[idx].sum(1), [2.5, 97.5]).tolist()


# ---------------------------------------------------------------------------------------------- the study
def choose_rules(dev: list[tuple[Part, set]], device: Part) -> tuple[dict[str, KofN], dict]:
    """Per hazard the rule with the most timely development detections summed over both budgets (then the smaller
    summed delay, then the shorter rule), each rule with its own thresholds on the device draw."""
    chosen, report = {}, {}
    for k in KEYS:
        scored = {}
        for kn in RULES:
            rule = KofN(*kn)
            hits, delay = 0, 0.0
            for budget in BUDGETS:
                params, t = calibrate_one(device, k, rule, budget)
                for g, allowed in dev:
                    if k not in allowed:
                        continue
                    m = np.array([hazard_of(r) == k for r in g.hw.rows])
                    d = event_delays(g.hw, rule(score(g, k, params) >= t, g.row))[m]
                    hits += int((d <= 5).sum())
                    delay += float(d[d <= 5].sum())
            scored[kn] = (hits, -delay, -kn[1])
        best = max(scored, key=scored.get)
        chosen[k] = KofN(*best)
        report[k] = dict(rule=list(best), candidates={f"{a}/{b}": dict(hits_5s=v[0], delay_sum=-v[1])
                                                    for (a, b), v in scored.items()})
    return chosen, report


def listener_check() -> dict:
    """Per tagger and hazard: ROC AUC of the hazard's mapped logit, development event windows (overlapping the event
    by >= 0.5 s) against the reviewed CochlScene Val background windows. A working tagger is far above 0.5."""
    from sklearn.metrics import roc_auc_score
    out = {}
    for t in TAGGERS:
        hw = HazardWindows.load(tagger_file(t, "dev_mix"))
        bg = HazardWindows.load(tagger_file(t, "hosp_val")).logits.astype(np.float32)
        inside = (np.minimum(hw.start_s + 2, hw.offset[hw.row]) - np.maximum(hw.start_s, hw.onset[hw.row])) >= 0.5
        own = np.array([hazard_of(r) for r in hw.rows])[hw.row]
        out[t] = {}
        for k in sorted(set(own[inside]) & set(KEYS)):
            cls = [c for part in SOURCES[k].part_classes for c in part]
            pos, neg = hw.logits[inside & (own == k)][:, cls].astype(np.float32).max(1), bg[:, cls].max(1)
            out[t][k] = float(roc_auc_score(np.r_[np.ones(len(pos)), np.zeros(len(neg))], np.r_[pos, neg]))
    return out


def strix_reference(store: RecordingStore) -> dict | None:
    """Strix 3.6 at its shipping thresholds on the same labels, from its stored real-life runs."""
    slugs = [s for s in store.slugs() if store.labels_of(s) is not None]
    if not all(store.model_file(s, "strix_3.6").exists() for s in slugs):
        return None
    released = json.loads((HERE.parent / "strix_3.6/results.json").read_text())["variants"]["3.6"]
    out = {}
    for site in ("hospital", "home"):
        delays, hazards, verdicts, seconds = [], [], Counter(), 0.0
        for slug in slugs:
            m = json.loads(store.model_file(slug, "strix_3.6").read_text())
            events = labelled_events(store.labels_of(slug), m)
            for e in events:
                d = detection_delays(m, site, e["hazard"], e["start"], e["end"])["aware"]
                delays.append(np.inf if d is None else d)
                hazards.append(e["hazard"])
            verdicts.update(inferred(ep, events) for ep in m["episodes"][site])
            seconds += store.meta(slug)["duration"]
        hours = seconds / 3600
        out[site] = dict(
            real=dict(headline=metrics([d for d, k in zip(delays, hazards) if k in HEADLINE]), all=metrics(delays),
                      classes={k: metrics([d for d, c in zip(delays, hazards) if c == k]) for k in sorted(set(hazards))},
                      alerts=dict(hours=hours, inferred_false=verdicts["bad"],
                                  inferred_false_per_hour=verdicts["bad"] / hours)),
            background=released[site]["background"], mixtures=released[site]["mixtures"])
    return out


def labels_digest(store: RecordingStore) -> dict:
    h = hashlib.sha256()
    n = Counter()
    for slug in store.slugs():
        lab = store.labels_of(slug)
        if lab is None:
            continue
        events = [(e["hazard"], e["start"], e["end"]) for e in lab["events"] if e["hazard"] != "other"]
        h.update(json.dumps([slug, events]).encode())
        n["recordings"] += 1
        n["events"] += len(events)
    return {**n, "events_sha256": h.hexdigest()}


def finite(v):
    if isinstance(v, dict):
        return {k: finite(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [finite(x) for x in v]
    if isinstance(v, float) and not np.isfinite(v):
        return str(v)
    if isinstance(v, np.generic):
        return finite(v.item())
    return v


def analyse() -> None:
    store = RecordingStore.named()
    draw_keys = [set(d) for d in json.loads((WORK / "hospital_draws.json").read_text())]
    out = dict(mapping={k: dict(zip(s.part_names, s.part_classes)) for k, s in SOURCES.items()},
               budgets_per_day_per_hazard=list(BUDGETS), rule_candidates=[list(r) for r in RULES],
               contrasts={k: list(v) for k, v in CONTRASTS.items()}, bar_points=BAR_POINTS,
               labels=labels_digest(store), extraction=json.loads((WORK / "extract_log.json").read_text()),
               listener_check=listener_check(), excluded=EXCLUDED, taggers={})
    hits = {}  # tagger -> budget -> (draws, events) timely hits on the real recordings, hospital thresholds
    false = {}  # tagger -> budget -> (draws, recordings) inferred false alerts, hospital thresholds
    events = None
    for tagger in ANALYSED:
        print(tagger, flush=True)
        cal_stream = load_part(tagger, "hosp_cal")
        draws = [cal_stream.select(np.array([r.bg_key in keys for r in cal_stream.hw.rows])) for keys in draw_keys]
        del cal_stream
        dev = [(load_part(tagger, "dev_mix"), set(HEADLINE) - {"baby_cry"}),
               (load_part(tagger, "dev_baby"), {"baby_cry"}), (load_part(tagger, "dev_cry"), {"adult_cry"})]
        rules, rule_report = choose_rules(dev, draws[HOSPITAL_DRAW])
        hosp_tests = {"cochlscene_val": load_part(tagger, "hosp_val"), "cochlscene_test": load_part(tagger, "test_bg")}
        test_mix = [(load_part(tagger, "test_mix"), set(HEADLINE)), (load_part(tagger, "test_cry"), {"adult_cry"})]
        home_cal = load_part(tagger, "home_cal")
        home_bg = load_part(tagger, "home_bg")
        home_mix = [(load_part(tagger, "home_mix"), set(HEADLINE)), (load_part(tagger, "home_cry"), {"adult_cry"})]
        recs = real_recordings(tagger, store)
        result = dict(rules={k: [r.k, r.n] for k, r in rules.items()}, rule_selection=rule_report)
        hits[tagger], false[tagger] = {}, {}
        for budget in BUDGETS:
            cals = [calibrate(d, rules, budget) for d in draws]
            device = cals[HOSPITAL_DRAW]
            reals = [real(recs, c, rules) for c in cals]
            if events is None:
                events = reals[0]["hazards"]
            assert (reals[0]["hazards"] == events).all()
            hits[tagger][budget] = np.stack([r["delays"] <= 5 for r in reals])
            false[tagger][budget] = np.stack([r["false"] for r in reals])
            hospital = dict(
                real=reals[HOSPITAL_DRAW]["summary"],
                real_headline_recall_by_draw=[r["summary"]["headline"]["recall_5s"] for r in reals],
                background={k: background(p, device, rules) for k, p in hosp_tests.items()},
                background_median_episodes_over_draws={
                    k: float(np.median([background(p, c, rules)["episodes"] for c in cals]))
                    for k, p in hosp_tests.items()},
                calibration_background=background(draws[HOSPITAL_DRAW], device, rules),
                test_mixtures=mixtures(test_mix, device, rules),
                development_mixtures=mixtures(dev, device, rules),
                thresholds={k: device.thresholds[k] for k in KEYS})
            home_c = calibrate(home_cal, rules, budget)
            home = dict(real=real(recs, home_c, rules)["summary"], background=background(home_bg, home_c, rules),
                        calibration_background=background(home_cal, home_c, rules),
                        test_mixtures=mixtures(home_mix, home_c, rules),
                        thresholds={k: home_c.thresholds[k] for k in KEYS})
            result[f"budget_{budget}"] = dict(
                hospital=hospital, home=home,
                allowed_episodes_per_hazard=dict(hospital=round(budget_per_hour(draws[HOSPITAL_DRAW], budget)
                                                                * stream_hours(draws[HOSPITAL_DRAW].hw)),
                                                 home=round(budget_per_hour(home_cal, budget)
                                                            * stream_hours(home_cal.hw))))
            print(tagger, budget, "hospital real headline", hospital["real"]["headline"],
                  "FA/h test", hospital["background"]["cochlscene_test"]["episodes_per_hour"], flush=True)
        out["taggers"][tagger] = result
    event_groups = np.array([source_group(store, r.slug) for r in recs for _ in r.events])
    rec_groups = np.array([r.group for r in recs])
    rec_hours = np.array([r.seconds / 3600 for r in recs])
    headline = np.isin(events, HEADLINE)
    contrasts = {}
    for name, (a, b) in CONTRASTS.items():
        contrasts[name] = {}
        for budget in BUDGETS:
            ha, hb = hits[a][budget], hits[b][budget]
            fa, fb = false[a][budget], false[b][budget]
            ra, rb = (out["taggers"][t][f"budget_{budget}"]["hospital"] for t in (a, b))
            contrasts[name][f"budget_{budget}"] = dict(
                delta_points=float(100 * (ha[HOSPITAL_DRAW, headline].mean() - hb[HOSPITAL_DRAW, headline].mean())),
                ci95=bootstrap(ha[:, headline], hb[:, headline], event_groups[headline],
                               np.ones(int(headline.sum()))),
                adult_cry_delta_points=float(100 * (ha[HOSPITAL_DRAW, events == "adult_cry"].mean()
                                                    - hb[HOSPITAL_DRAW, events == "adult_cry"].mean())),
                real_inferred_fa_per_h_delta=float((fa[HOSPITAL_DRAW].sum() - fb[HOSPITAL_DRAW].sum()) / rec_hours.sum()),
                real_inferred_fa_per_h_delta_ci95=bootstrap(fa, fb, rec_groups, rec_hours, scale=1),
                background_episodes={t: {k: r["background"][k]["episodes"] for k in r["background"]}
                                     for t, r in ((a, ra), (b, rb))})
    primary = [contrasts["primary"][f"budget_{b}"] for b in BUDGETS]
    dev_recall = {t: [out["taggers"][t][f"budget_{b}"]["hospital"]["development_mixtures"]["headline"]["recall_5s"]
                      for b in BUDGETS] for t in ("dymn20", "mn04")}
    port_suspect = all(d < m for d, m in zip(dev_recall["dymn20"], dev_recall["mn04"]))
    if all(c["delta_points"] >= BAR_POINTS and c["ci95"][0] > 0 for c in primary):
        verdict = ("inconclusive: the recall gain comes with more false alarms on the real recordings"
                   if any(c["real_inferred_fa_per_h_delta_ci95"][0] > 0 for c in primary)
                   else "stronger listener separates the hazards better: build the trained teacher")
    elif all(c["ci95"][0] <= 0 <= c["ci95"][1] and abs(c["delta_points"]) < BAR_POINTS for c in primary):
        verdict = ("dymn20 port suspect: it is below MN04 on the development mixtures at both budgets" if port_suspect
                   else "no listener gap: the bottleneck is not the backbone; next step is data")
    else:
        verdict = "inconclusive"
    control_ok = all(contrasts["known_gap_control"][f"budget_{b}"]["delta_points"] > 0 for b in BUDGETS)
    out.update(results_by_contrast=contrasts, known_gap_control_resolved=control_ok,
               development_headline_recall=dev_recall,
               verdict=verdict if control_ok else "invalid: the known gap (MN04 over MN01) was not resolved",
               source_videos=int(len(np.unique(rec_groups))), strix_3_6_reference=strix_reference(store))
    save_json(HERE / "results.json", finite(out))
    print(json.dumps(finite({k: out[k] for k in ("results_by_contrast", "known_gap_control_resolved", "verdict")}),
                     indent=1), flush=True)
