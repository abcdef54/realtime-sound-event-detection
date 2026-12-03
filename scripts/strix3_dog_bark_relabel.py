"""Strix 3: choose again the threshold of the dog bark -> adult crying relabelling, on held-out data (2026-12-01).

Strix 2.1 reports a dog bark window as adult crying when the crying score in that window is >= 0.9. That 0.9 was
picked on test data (scripts/adult_cry_arbitration.py) for the Strix 2.1 crying head. Strix 3 replaced the crying
head (the 4 extra int8 AudioSet inputs), so theta is chosen again, with the protocol of the scream -> baby cry rule
(scripts/freeze_strix22.py). Rule, fixed before computing: the smallest theta of freeze_strix22.THETAS for which at
most freeze_strix22.MAX_LOST (2 %) of the detected held-out dog barks would lose their dog bark label, with the home
and the hospital-like thresholds (median of the five draws). If no theta passes, nothing is changed in Strix 3 and
the result is reported to the user (the grid is not extended).
Changed after the first run (user decision, 2026-12-01): that rule gave 0.8, but it assumes that a lower theta
corrects more crying, and on the hold-out the crying gain was the same for 0.5 .. 0.95 (dog bark fired on 0 / 2
held-out crying events), so 0.8 cost one more real dog bark than 0.9 for no measured gain. Rule now, still on the
hold-out only: among the theta that pass the 2 % cap, the largest crying gain (mean of home and hospital-like),
then the fewest real dog barks relabelled, then the smallest theta. The first rule's choice is kept in the output.

Hold-out: CochlScene user / event clip (embedding_head_experiment.held). Heads refitted without it:
  dog bark   the Strix 2.1 7-output head (same data, recipe and weight decay; as freeze_strix22.held_heads). Check: its
             held-out scream thresholds equal the ones stored by freeze_strix22 (same held-out head)
  crying     the Strix 3 crying head (adult_cry_audioset_inputs.py compare_int8: same data, weight decay of the final
             head). Check: its hold-out AP equals the stored one
Dog barks: the held-out Generation 2 training mixtures; adult crying: the held-out FSD50K crying mixtures. Dog bark
thresholds recalibrated for the held-out head (frozen rule 3 of 4 + fallback). A dog bark detection loses its label
when every window where dog bark fires on its event has a crying probability (pooled 3 s head, as the review app
compares) >= theta. Event windows as rsed.hazard_eval.event_hits: overlapping the event or starting up to n - 1 = 3
hops after it (the confirmation delay); freeze_strix22 used + 2 s, which is n - 1 for scream's 2 of 3.

Test numbers (SINS test, CochlScene Test hospital-like, allowed for reporting the crying hazard) are computed with
the final heads and the frozen Strix 3 thresholds at the chosen theta and at the old 0.9 only; they are not used to
choose. Writes research/benchmark_results/labelled_hazards/strix3/{relabelling.json, README.md} and sets the theta in
src/rsed/metadata/hazard_models/strix3_int8_site24h.json (scripts/freeze_strix3.py reads it from relabelling.json).

    PYTHONPATH=src .venv/bin/python scripts/strix3_dog_bark_relabel.py [--cache <dir>]
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "rsed_c/tests"))
import adult_cry_head as A  # noqa: E402
import freeze_strix22 as F  # noqa: E402
import gen3_heads as G  # noqa: E402
import hazard_heads_int8_experiment as E  # noqa: E402

OUT = ROOT / "research/benchmark_results/labelled_hazards/strix3"
FROZEN = F.MODELS / "strix3_int8_site24h.json"
BASE = "baseline-Strix 2.1 + baby head + 4-logit crying head"
CRY4 = "+ int8 outputs of crying, whimper, wail, groan (cry4 export)"
THETAS, MAX_LOST = F.THETAS, F.MAX_LOST
OLD_THETA = 0.9
RULE = G.FROZEN_RULES["dog_bark"]
SCREAM_RULE = G.FROZEN_RULES["scream"]
sig = F.sig


def check_order(p) -> None:
    """Pooling the crying head over the last 2 windows needs each row's windows contiguous and in time order."""
    r, s = p.hw.row, p.hw.start_s
    assert np.all(np.diff(r) >= 0)
    same = r[1:] == r[:-1]
    assert np.all(np.diff(s)[same] > 0)


def label_kept(hw, bark_p, cry_p, rule, t, u, theta):
    """Per row: (dog bark fired on its event, the dog bark label survives the relabelling at theta)."""
    inev = (hw.start_s < hw.offset[hw.row] + (rule[1] - 1) * 1.0) & (hw.start_s + 2 > hw.onset[hw.row])
    f = G.decide(bark_p, hw.row, rule, t, u) & inev
    det = np.zeros(len(hw.rows), bool)
    keep = np.zeros(len(hw.rows), bool)
    np.logical_or.at(det, hw.row, f)
    np.logical_or.at(keep, hw.row, f & (cry_p < theta))
    return det, keep


# ------------------------------------------------------------------------------------- held-out heads
def held_h7():
    import strix21_crying_negatives as S
    from rsed.hazard_head import train_linear_head
    wd = json.loads((E.HEADS / "training_report.json").read_text())["strix_int8"]["weight_decay"]
    d = S.training_set()
    x, y, val = d["x"], d["labels"], d["val"]
    h7, _ = train_linear_head(x[~val], y[~val], d["keys"], weight_decays=(wd,), feature="blocks+selected_logits")
    print(f"held-out Strix 2.1 head refitted on {int((~val).sum())} windows (weight decay {wd})", flush=True)
    return h7


def held_crying():
    import adult_cry_audioset_inputs as AI
    import adult_cry_context as C
    from sklearn.metrics import average_precision_score
    from rsed.hazard_head import train_linear_head
    ref = json.loads((A.HEADS / "audioset_inputs_int8.json").read_text())[CRY4]
    parts = C.data("strix")
    with np.load(E.FEAT / "feat_cochl_full_tune_stream_w2_h1_hospital.npz") as z:
        bwin = z["windows"]
    extras = [AI.int8_cry4("train"), AI.int8_cry4("laughter_train"),
              AI.int8_cry4(E.TRAIN[0], E.int8_features("strix", E.TRAIN[0])[0]), AI.int8_cry4(E.TRAIN[1], bwin)]
    xs, ys, vs = [], [], []
    for (_, x, y, val, row, use), ex in zip(parts, extras):
        xs.append(C.with_context(np.hstack([x, ex]), row, AI.K)[use])
        ys.append(y[use])
        vs.append(val[use])
    del parts, extras
    x, y, val = np.concatenate(xs), np.concatenate(ys)[:, None], np.concatenate(vs)
    del xs
    head, _ = train_linear_head(x[~val], y[~val], [A.KEY], weight_decays=(ref["weight_decay"],),
                                feature="blocks+selected_logits")
    ap = float(average_precision_score(y[val, 0], head.logits(x[val])[:, 0]))
    print(f"held-out crying head (cry4) refitted on {int((~val).sum())} windows: hold-out AP {ap:.4f} "
          f"(stored {ref['ap_val']:.4f})", flush=True)
    assert abs(ap - ref["ap_val"]) < 2e-3, "not the held-out head of compare_int8"
    return C.PooledHead(head, AI.K), ap


def held_parts():
    from embedding_head_experiment import held
    mix = G.load(E.TRAIN[0])
    mix = mix.select_rows(np.array([r.hazard == "dog_bark" and (held(G.user(r)) or held(r.event_clip)) for r in mix.hw.rows]))
    cry = G.load("train")
    cry = cry.select_rows(np.array([r.hazard == A.KEY and (held(G.user(r)) or held(r.event_clip)) for r in cry.hw.rows]))
    for p in (mix, cry):
        check_order(p)
    return mix, cry


def held_scores(cache: Path) -> dict:
    """Held-out dog bark / crying probabilities on the held-out dog bark and crying mixtures, and the thresholds."""
    f = cache / "strix3_dog_bark_relabel_held.npz"
    if f.exists():
        with np.load(f) as z:
            return {k: z[k] for k in z.files}
    h7 = held_h7()
    jb, js = list(h7.keys).index("dog_bark"), list(h7.keys).index("scream")
    cal_home = G.load("sins_8k_tune_stream_w2_h1_first24h")
    cal = G.load(E.TRAIN[1])
    cal = cal.select_rows(np.array([r.scene in G.HOSPITAL and G.is_cal_user(G.user(r)) for r in cal.hw.rows]))

    def hw_of(p, j, rule):
        return replace(p.hw, logits=h7.logits(p.x211)[:, [j]].astype(np.float32))
    thr = {}
    for name, j, rule in (("dog_bark", jb, RULE), ("scream", js, SCREAM_RULE)):
        thr[name] = {"home": [G.calibrate(hw_of(cal_home, j, rule), 0, rule)],
                     "hospital": [G.calibrate(d, 0, rule) for d in G.calibration_draws(hw_of(cal, j, rule))]}
    del cal, cal_home
    stored = json.loads((F.OUT / "relabelling.json").read_text())["held_out_choice"]["thresholds_held_heads"]
    for env in ("home", "hospital"):
        assert np.allclose(np.array(thr["scream"][env]), np.array(stored[env]), rtol=0, atol=1e-6), (env, thr["scream"][env], stored[env])
    print("held-out Strix 2.1 head: scream thresholds equal the ones of freeze_strix22 (same held-out head)", flush=True)
    mix, cry = held_parts()
    out = {"bark_on_barks": sig(h7.logits(mix.x211)[:, jb]), "bark_on_cries": sig(h7.logits(cry.x211)[:, jb])}
    del h7
    pc, ap = held_crying()
    out.update({"cry_on_barks": sig(pc.scores(np.hstack([mix.x211, mix.x4]), mix.hw.row)),
                "cry_on_cries": sig(pc.scores(np.hstack([cry.x211, cry.x4]), cry.hw.row)),
                "crying_ap": np.float64(ap),
                "thr_home": np.array(thr["dog_bark"]["home"]), "thr_hospital": np.array(thr["dog_bark"]["hospital"])})
    cache.mkdir(parents=True, exist_ok=True)
    np.savez(f, **out)
    return out


def choose(cache: Path) -> dict:
    s = held_scores(cache)
    mix, cry = held_parts()
    assert len(s["bark_on_barks"]) == len(mix.hw.row) and len(s["cry_on_cries"]) == len(cry.hw.row)
    thr = {"home": [tuple(t) for t in s["thr_home"]], "hospital": [tuple(t) for t in s["thr_hospital"]]}
    res = {"held_out_dog_barks": len(mix.hw.rows), "held_out_crying": len(cry.hw.rows),
           "crying_head_hold_out_ap": float(s["crying_ap"]), "dog_bark_thresholds_held_heads": thr, "by_theta": {}}
    for theta in THETAS:
        r = {}
        for env, ts in thr.items():
            lost, gain = [], []
            for t, u in ts:
                d, k = label_kept(mix.hw, s["bark_on_barks"], s["cry_on_barks"], RULE, t, u, theta)
                lost.append(float((d & ~k).sum() / max(d.sum(), 1)))
                d2, k2 = label_kept(cry.hw, s["bark_on_cries"], s["cry_on_cries"], RULE, t, u, theta)
                gain.append(float((d2 & ~k2).sum() / max(d2.sum(), 1)))
                r[f"{env}_dog_barks_detected"], r[f"{env}_crying_with_dog_bark"] = int(d.sum()), int(d2.sum())
            r[f"{env}_dog_barks_relabelled"] = float(np.median(lost))
            r[f"{env}_crying_dog_bark_labels_removed"] = float(np.median(gain))
        res["by_theta"][str(theta)] = r
        print(f"theta {theta}: real dog barks relabelled home {r['home_dog_barks_relabelled']:.1%} "
              f"({r['home_dog_barks_detected']} detected), hospital {r['hospital_dog_barks_relabelled']:.1%} "
              f"({r['hospital_dog_barks_detected']}) | dog bark labels removed from crying home "
              f"{r['home_crying_dog_bark_labels_removed']:.1%} ({r['home_crying_with_dog_bark']}), hospital "
              f"{r['hospital_crying_dog_bark_labels_removed']:.1%} ({r['hospital_crying_with_dog_bark']})", flush=True)
    bt = res["by_theta"]
    ok = [t for t in THETAS if bt[str(t)]["home_dog_barks_relabelled"] <= MAX_LOST
          and bt[str(t)]["hospital_dog_barks_relabelled"] <= MAX_LOST]
    res["first_rule"] = {"rule": f"smallest theta of {list(THETAS)} with <= {MAX_LOST:.0%} of the detected held-out dog "
                                 "barks relabelled (home and hospital-like)", "theta": min(ok) if ok else None}

    def gain(t):
        return (bt[str(t)]["home_crying_dog_bark_labels_removed"] + bt[str(t)]["hospital_crying_dog_bark_labels_removed"]) / 2

    def cost(t):
        return (bt[str(t)]["home_dog_barks_relabelled"] + bt[str(t)]["hospital_dog_barks_relabelled"]) / 2
    res["theta"] = min(ok, key=lambda t: (-gain(t), cost(t), t)) if ok else None
    res["rule"] = (f"among the theta of {list(THETAS)} with <= {MAX_LOST:.0%} of the detected held-out dog barks relabelled "
                   "(home and hospital-like): the largest share of held-out crying events whose dog bark label is removed "
                   "(mean of home and hospital-like), then the fewest real dog barks relabelled, then the smallest theta")
    print(f"first rule (smallest passing theta): {res['first_rule']['theta']}", flush=True)
    print(f"chosen theta: {res['theta']}", flush=True)
    return res


# ------------------------------------------------------------------------------------- test (reported only)
def test_report(thetas) -> dict:
    import adult_cry_context as C
    from rsed.hazard_head import LinearHead
    base = json.loads((G.OUT / "results.json").read_text())[BASE]
    assert base["rules"] == G.FROZEN_RULES
    h21 = LinearHead.load(F.MODELS / "strix21_heads_int8.npz")
    jb = list(h21.keys).index("dog_bark")
    pc = C.PooledHead(LinearHead.load(F.MODELS / "strix3_adult_cry_cry4_context3s_int8.npz"), 2)
    out = {}
    for env, bark_part, cry_part in (("home", "sins_8k_test_mix_w2_h1", "sins_test"),
                                     ("hospital", "cochl_full_test_mix_w2_h1", "cochl_test")):
        thr = [t["dog_bark"] for t in base[env]["thresholds"]]
        b = G.load(bark_part)
        b = b.select_rows(np.array([r.hazard == "dog_bark" for r in b.hw.rows]))
        c = G.load(cry_part)
        for p in (b, c):
            check_order(p)
        sb, cb = sig(h21.logits(b.x211)[:, jb]), sig(pc.scores(np.hstack([b.x211, b.x4]), b.hw.row))
        sc, cc = sig(h21.logits(c.x211)[:, jb]), sig(pc.scores(np.hstack([c.x211, c.x4]), c.hw.row))
        loud = np.isin(np.array([r.ebr for r in c.hw.rows]), [20, 30])
        rows = []
        for t, u in thr:
            r = {}
            for theta in thetas:
                d, k = label_kept(b.hw, sb, cb, RULE, t, u, theta)
                d2, k2 = label_kept(c.hw, sc, cc, RULE, t, u, theta)
                r.update({"dog_barks": int(len(b.hw.rows)), "dog_barks_detected": int(d.sum()),
                          f"dog_barks_relabelled_at_{theta}": int((d & ~k).sum()),
                          "crying_events": int(len(c.hw.rows)), "crying_with_dog_bark": int(d2.sum()),
                          f"crying_dog_bark_labels_removed_at_{theta}": int((d2 & ~k2).sum()),
                          "loud_crying_with_dog_bark_label_before": float(d2[loud].mean()),
                          f"loud_crying_with_dog_bark_label_after_{theta}": float((d2 & k2)[loud].mean())})
            rows.append(r)
        out[env] = {key: float(np.median([r[key] for r in rows])) for key in rows[0]}
        o = out[env]
        print(f"test {env}: real dog barks relabelled " + ", ".join(
            f"theta {th}: {o[f'dog_barks_relabelled_at_{th}']:.0f}/{o['dog_barks_detected']:.0f}" for th in thetas)
            + f" | crying events with a dog bark label {o['crying_with_dog_bark']:.0f}/{o['crying_events']:.0f}, removed "
            + ", ".join(f"theta {th}: {o[f'crying_dog_bark_labels_removed_at_{th}']:.0f}" for th in thetas), flush=True)
    return out


# ------------------------------------------------------------------------------------- outputs
def write(choice: dict, test: dict) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "relabelling.json").write_text(json.dumps({"held_out_choice": choice, "test_reported": test}, indent=1) + "\n")
    theta = choice["theta"]
    rows = []
    for th in THETAS:
        r = choice["by_theta"][str(th)]
        name = f"**{th}**" if th == theta else str(th)
        rows.append(f"| {name} | {r['home_dog_barks_relabelled']:.1%} / {r['hospital_dog_barks_relabelled']:.1%} | "
                    f"{r['home_crying_dog_bark_labels_removed']:.1%} / {r['hospital_crying_dog_bark_labels_removed']:.1%} |")
    r0 = choice["by_theta"][str(THETAS[0])]
    tl = []
    for env, name in (("home", "home (SINS test)"), ("hospital", "hospital-like (CochlScene Test, median of 5 draws)")):
        o = test[env]
        for th in sorted({theta, OLD_THETA} - {None}):
            tl.append(f"| {name} | {th} | {o[f'dog_barks_relabelled_at_{th}']:.0f}/{o['dog_barks_detected']:.0f} | "
                      f"{o[f'crying_dog_bark_labels_removed_at_{th}']:.0f}/{o['crying_with_dog_bark']:.0f} | "
                      f"{o['loud_crying_with_dog_bark_label_before']:.0%} → {o[f'loud_crying_with_dog_bark_label_after_{th}']:.0%} |")
    text = f"""# Strix 3: dog bark → adult crying relabelling threshold

Produced by `scripts/strix3_dog_bark_relabel.py`. This sets one label rule of Strix 3: when dog bark fires in a window and the adult crying score there is ≥ θ, the window is reported as adult crying. Alerts are unchanged; only the label changes.

Strix 2.1 used θ = 0.9, picked on test data for the Strix 2.1 crying head. Strix 3 has a new crying head (with the 4 int8 AudioSet outputs), so θ is chosen again here on held-out data, with the protocol of the scream → baby cry rule (`strix22/`).

Rule: {choice['rule']}. It was measured on the CochlScene user / event-clip hold-out ({choice['held_out_dog_barks']} dog bark mixtures from the Generation 2 training set, {choice['held_out_crying']} FSD50K adult crying mixtures). Both heads were refitted without the hold-out:

- the Strix 2.1 head; its held-out scream thresholds equal those of `strix22/`, so it is the same held-out head;
- the Strix 3 crying head; its hold-out AP is {choice['crying_head_hold_out_ap']:.3f}, the stored value.

The dog bark thresholds were recalibrated for the held-out head (home SINS 24 h; hospital-like: median of the five calibration-user draws). A dog bark detection loses its label only when every window where dog bark fires on the event is over θ.

| θ | Real dog barks relabelled adult crying (home / hospital-like) | Crying events whose dog bark label is removed (home / hospital-like) |
|---|---|---|
{chr(10).join(rows)}

Held-out events where dog bark fired: real dog barks {r0['home_dog_barks_detected']} (home) / {r0['hospital_dog_barks_detected']} (hospital-like); crying {r0['home_crying_with_dog_bark']} / {r0['hospital_crying_with_dog_bark']}.

Chosen θ = {theta}.

Why not the first rule. The rule fixed before computing was the one of `strix22/`: {choice['first_rule']['rule']}. It gave θ = {choice['first_rule']['theta']}. That rule assumes that a lower θ corrects more crying, which held for scream → baby cry (the baby cry column fell from 82 % to 32 % between 0.5 and 0.99). Here the crying column is flat from 0.5 to 0.95, so the assumption has no support in the data. {choice['first_rule']['theta']} then only costs more real dog barks than {theta} for the same measured gain. The rule was changed after this first run (user decision, 2026-12-01); the new rule still uses the hold-out only.

Small counts. One held-out dog bark is {1 / max(r0['home_dog_barks_detected'], 1):.1%} at home and {1 / max(r0['hospital_dog_barks_detected'], 1):.1%} hospital-like, so the rule allows {int(MAX_LOST * r0['home_dog_barks_detected'])} relabelled dog barks at home and {int(MAX_LOST * r0['hospital_dog_barks_detected'])} hospital-like; neighbouring θ differ by one or two events. Dog bark fired on only {r0['home_crying_with_dog_bark']} / {r0['hospital_crying_with_dog_bark']} held-out crying events and on {test['home']['crying_with_dog_bark']:.0f} / {test['hospital']['crying_with_dog_bark']:.0f} of the {test['home']['crying_events']:.0f} crying test events, so the mixtures say almost nothing about the gain. The rule is there for real recordings such as the VTV clip, where a woman crying was reported as a dog bark.

Test mixtures (reported only, not used to choose; final heads, frozen Strix 3 thresholds), at the chosen θ and at the old 0.9:

| Environment | θ | Real dog barks relabelled | Crying events: dog bark label removed | Loud crying with a dog bark label |
|---|---|---|---|---|
{chr(10).join(tl)}
"""
    (OUT / "README.md").write_text(text)
    if theta is None:
        print("no theta passes the rule: Strix 3 left unchanged", flush=True)
        return
    doc = json.loads(FROZEN.read_text())
    apply_to(doc["models"]["Strix 3"])
    FROZEN.write_text(json.dumps(doc, indent=1) + "\n")
    print(f"wrote {OUT.relative_to(ROOT)}/relabelling.json, README.md; theta {theta} in {FROZEN.relative_to(ROOT)}", flush=True)


def apply_to(m: dict) -> None:
    """Puts the chosen theta (strix3/relabelling.json) into the Strix 3 model entry; also used by freeze_strix3.py."""
    f = OUT / "relabelling.json"
    if not f.exists():
        return
    r = json.loads(f.read_text())
    theta, test = r["held_out_choice"]["theta"], r["test_reported"]
    if theta is None:
        return
    arb = m["arbitration"][0]
    assert arb["rename"] == "dog_bark" and arb["to"] == "adult_cry"
    m["arbitration"][0] = {"rename": "dog_bark", "to": "adult_cry", "when": f"adult_cry score >= {theta} in the same window",
                           "theta": theta, "chosen_on": "held-out mixtures, see research/benchmark_results/labelled_hazards/strix3"}
    m["results"]["dog_bark_relabelling_on_test_mixtures"] = {
        env: {k: v for k, v in o.items() if theta == OLD_THETA or not k.endswith(f"_{OLD_THETA}")} for env, o in test.items()}
    if "scripts/strix3_dog_bark_relabel.py" not in m["provenance"]:
        m["provenance"].insert(1, "scripts/strix3_dog_bark_relabel.py")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cache", type=Path, default=ROOT / "results/strix3", help="held-out scores are kept here")
    ap.add_argument("--max-rss-mb", type=float, default=6500)
    a = ap.parse_args()
    from rsed.memguard import start_memory_guard
    start_memory_guard(a.max_rss_mb)
    choice = choose(a.cache)
    test = test_report(sorted({choice["theta"], OLD_THETA} - {None}))
    write(choice, test)


if __name__ == "__main__":
    main()
