"""Generation 3 heads: one linear head per variant for the 7 trainable hazards (+ baby cry) (+ adult crying).

Features: results/gen3 (scripts/gen3_features.py): the Strix int8 feature model's 211 values (byte-identical to
Generation 2) + 4 new int8 AudioSet outputs (Crying, Whimper, Wail/moan, Groan) for every window.

Variants (direction x context, all with the 4 new inputs; ablation without them for direction 3):
  D0  7 hazards                      control: the same 7 outputs as Strix 2.1, retrained on the new data
  D1  7 hazards + baby cry           + the baby cry mixtures (positives for baby cry, negatives for the rest)
  D2  7 hazards + adult crying       + the adult crying and laughter mixtures
  D3  7 + baby cry + adult crying    + both
  context 2s (the window), 3s_all ([x_t, mean(x_{t-1}, x_t)] for every output), 3s_long (3 s only for the long
  sounds: alarm, siren, dog bark, baby cry, adult crying; 2 s for explosion, glass break, scream, fireworks)
Data protocol (same for every variant and the baselines):
  * hospital-like CochlScene Train clips (Cafe, CrowdedIndoor, Elevator, Restaurant) are split by user (crc32 of
    the user id, 50/50): calibration users give the five 24 h hospital-like calibration draws and are never used
    for training (no stream window, no mixture on their clips); the other users and all 9 other scenes train
  * training negatives: every window of the CochlScene Train streams outside the calibration users (contiguous,
    so the context can be pooled), the other hazards' mixtures; hold-out for the weight decay and for choosing
    rules: CochlScene users / event clips with crc32 % 5 == 0 (embedding_head_experiment.held)
  * weight decay chosen per output on the hold-out (best average precision); head vs AudioSet per hazard by the
    Generation 2 rule (hold-out AP); k-of-n rule per hazard re-chosen (held-out mixtures, held-out head,
    thresholds from the calibration draws); the frozen Strix 2 / 2.1 rules are reported too
  * thresholds: 0.5 false alarms per hour split over the 8 hazards (0.0625 each) + the same share for adult crying;
    home = SINS 24 h, hospital-like = the five calibration-user draws (medians reported)
  * selection (not on test; rule fixed before run 2): among the trained variants with their own rules, the highest
    held-out recall mean over the 9 hazards with CochlScene Val hospital-like false alarms <= 7 (Poisson 95 % bound of
    the budget over its 6.5 h). Then reported on SINS test, CochlScene Test hospital-like, the VTV clip and the
    real-life recordings.
  * diagnostic: every trained variant is also scored with the frozen Strix 2.1 rules and sources (explosion and
    fireworks = AudioSet), thresholds recalibrated, to separate the new heads from the new rule / source choice
  * the trained heads are saved per variant (heads/<variant>.npz: W, b, mean, std per sub-head + meta)
Baselines re-calibrated under the same protocol: Strix 2.1, Strix 2.1 + the separate baby cry head.

    PYTHONPATH=src .venv/bin/python scripts/gen3_heads.py [--variants D3-3s_all ...]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import zlib
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "rsed_c/tests"))
import adult_cry_head as A  # noqa: E402
import hazard_heads_int8_experiment as E  # noqa: E402

import os
FEAT = Path(os.environ.get("GEN3_FEAT", ROOT / "results/gen3"))
SMOKE = bool(os.environ.get("GEN3_SMOKE"))
OUT = ROOT / "research/benchmark_results/labelled_hazards/gen3_heads"
META = ROOT / "rsed_c/deployed/strix_cry4_features.json"
K7 = E.trainable_keys()  # explosion, glass_break, scream, alarm, siren, fireworks, dog_bark
ALL9 = ["explosion", "glass_break", "scream", "alarm", "baby_cry", "siren", "fireworks", "dog_bark", "adult_cry"]
EIGHT = ALL9[:8]  # the 8 hazards of Strix 2 (system recall, 0.5/8 budget each)
LONG = {"alarm", "siren", "dog_bark", "baby_cry", "adult_cry"}
HOSPITAL = A.SCENES
BUDGET = 0.5 / 8
DIRECTIONS = {"D0": K7, "D1": K7 + ["baby_cry"], "D2": K7 + ["adult_cry"], "D3": K7 + ["baby_cry", "adult_cry"]}
CONTEXTS = ("2s", "3s_all", "3s_long")
AUDIOSET = {"explosion": [426, 436], "glass_break": [], "scream": [], "alarm": [399, 400, 310],
            "siren": [396, 397, 322, 323, 324, 325], "fireworks": [432, 433], "dog_bark": [75, 79, 77],
            "baby_cry": [23], "adult_cry": None}  # adult crying: max of the 4 new int8 outputs
WDS = (0.0, 1e-4, 1e-3, 1e-2, 3e-2, 1e-1)  # run 1 (up to 1e-2) chose the top of the grid for most outputs


def is_cal_user(user: str) -> bool:
    return zlib.crc32((user + "|calibration").encode()) % 2 == 0


# ------------------------------------------------------------------------------------------- data
class Part:
    """Windows of one part: hw (rows, row, start_s, onset, offset), x211 / x4 dequantised, in window order."""

    def __init__(self, hw, x211, x4):
        self.hw, self.x211, self.x4 = hw, x211, x4

    def select_rows(self, keep_rows):
        w = keep_rows[self.hw.row]
        return Part(self.hw.select_rows(keep_rows), self.x211[w], self.x4[w])


def dequant():
    m = json.loads(META.read_text())
    _, scale, zp = E.columns(m)
    q = [m["int8"]["outputs"][n] for n in m["extra_outputs"]]
    s4 = np.array([x["scale"] for x in q], np.float32)
    z4 = np.array([x["zero_point"] for x in q], np.float32)
    return (lambda r: (r.astype(np.float32) - zp) * scale), (lambda r: (r.astype(np.float32) - z4) * s4)


D211, D4 = dequant()
TAGS = json.loads(META.read_text())["direct_audioset_classes"]


def load(part: str) -> Part:
    from rsed.hazard_mix import HazardWindows, MixRow
    with np.load(FEAT / f"feat_{part.replace('/', '__')}.npz") as z:
        s = z["strix"] if "strix" in z.files else z["tyto"]  # results/gen3 (Strix) or results/gen3_tyto (Tyto 3.2)
        c, windows, sha = z["cry4"], z["windows"], str(z["manifest_sha256"])
    if part.startswith("real_life/"):
        n = len(s)
        hw = HazardWindows(np.zeros((n, 1), np.float32), np.zeros(n, np.int64), (np.arange(n) * 1.0).astype(np.float32), np.array([np.nan]),
                           np.array([np.nan]), [None], {"window_seconds": 2.0, "hop_seconds": 1.0})
    elif part in A.PARTS or part == "baby_train":
        rows = json.loads((ROOT / f"results/adult_cry/{part}_rows.json").read_text())
        with np.load(ROOT / f"results/adult_cry/{part}.npz") as z:
            hw = HazardWindows(np.zeros((len(z["row"]), 1), np.float32), z["row"], z["start_s"], z["onset"], z["offset"], [MixRow(**r) for r in rows],
                               {"window_seconds": 2.0, "hop_seconds": 1.0})
    else:  # only the arrays needed (the cache also holds 527 logits and FP32 embeddings per window)
        with np.load(ROOT / f"cache/v6/hazards_mn04_{part}.npz", allow_pickle=False) as z:
            meta = json.loads(str(z["meta_json"]))
            hw = HazardWindows(np.zeros((len(z["row"]), 1), np.float32), z["row"], z["start_s"], z["onset"], z["offset"],
                               [MixRow(**r) for r in json.loads(str(z["rows_json"]))], meta)
        assert hw.meta["manifest_sha256"] == sha, part
        keep = np.zeros(len(hw.rows), bool)
        keep[np.unique(hw.row[windows])] = True
        hw = hw.select_rows(keep)
    assert len(hw.row) == len(s), (part, len(hw.row), len(s))
    return Part(hw, D211(s), D4(c))


def user(row) -> str:
    from embedding_head_experiment import user_of
    return user_of(row)


def calibration_clip(row) -> bool:
    return row is not None and row.scene in HOSPITAL and row.bg_key.startswith("cochl/Train") and is_cal_user(user(row))


def training_parts(direction: str) -> list:
    """[(Part, Y (W, n_out) uint8, use (W,), val (W,))] for the outputs of `direction`."""
    from embedding_head_experiment import held
    from rsed.hazard_head import window_labels
    keys = DIRECTIONS[direction]
    review = {f"dev/{r['fname']}" for r in A._review() if r["label"] == A.KEY}
    out = []

    def add(part, y_cols, use):
        val = np.array([held(user(r)) or (bool(r.hazard) and held(r.event_clip)) for r in part.hw.rows])[part.hw.row]
        out.append((part, y_cols, use, val))

    mix = load(E.TRAIN[0]).select_rows(np.array([not calibration_clip(r) for r in load_rows(E.TRAIN[0])]))
    y7, use = window_labels(replace(mix.hw, logits=np.zeros((len(mix.hw.row), 1), np.float32)), K7)
    use &= np.array([not (r.hazard and r.event_clip in review) for r in mix.hw.rows])[mix.hw.row]
    add(mix, _cols(keys, {k: y7[:, j] for j, k in enumerate(K7)}, len(mix.hw.row)), use)
    bg = load(E.TRAIN[1])
    bg = bg.select_rows(np.array([not calibration_clip(r) for r in bg.hw.rows]))
    add(bg, _cols(keys, {}, len(bg.hw.row)), np.ones(len(bg.hw.row), bool))
    extra = {"D1": ["baby_train"], "D2": ["train", "laughter_train"], "D3": ["baby_train", "train", "laughter_train"]}
    for p in extra.get(direction, []):
        part = load(p)
        part = part.select_rows(np.array([not calibration_clip(r) for r in part.hw.rows]))
        y, use = A.crying_labels({"onset": part.hw.onset, "offset": part.hw.offset, "row": part.hw.row, "start_s": part.hw.start_s})
        lab = {"baby_train": "baby_cry", "train": "adult_cry"}.get(p)
        add(part, _cols(keys, {lab: y} if lab else {}, len(part.hw.row)), use if lab else np.ones(len(part.hw.row), bool))
    return out


_ROWS = {}


def load_rows(part):
    if part not in _ROWS:
        _ROWS[part] = E.manifest(part).rows
    return _ROWS[part]


def _cols(keys, pos: dict, n: int) -> np.ndarray:
    y = np.zeros((n, len(keys)), np.uint8)
    for j, k in enumerate(keys):
        if k in pos:
            y[:, j] = pos[k]
    return y


def inputs(part: Part, k: int, use4: bool = True, idx: np.ndarray | None = None, out: np.ndarray | None = None) -> np.ndarray:
    """[x_t] (k = 1) or [x_t, mean(x_{t-1}, x_t)] (k = 2, previous window of the same clip; the first window of a
    clip uses itself), x = 211 (+ 4) values, float32, for windows idx, written in chunks into out (training matrix).
    Same values as adult_cry_context.with_context (which pools in float64 over the whole part)."""
    assert k in (1, 2)
    idx = np.arange(len(part.hw.row)) if idx is None else idx
    d0 = part.x211.shape[1] + (part.x4.shape[1] if use4 else 0)
    out = np.empty((len(idx), d0 * k), np.float32) if out is None else out
    row = part.hw.row
    first = np.r_[True, row[1:] != row[:-1]]
    get = (lambda ii: np.hstack([part.x211[ii], part.x4[ii]])) if use4 else (lambda ii: part.x211[ii])
    for a in range(0, len(idx), 65536):
        ii = idx[a:a + 65536]
        xa = get(ii)
        out[a:a + len(ii), :d0] = xa
        if k == 2:
            out[a:a + len(ii), d0:] = (xa + get(np.where(first[ii], ii, ii - 1))) * np.float32(0.5)
    return out


# ------------------------------------------------------------------------------------------ training
def fit(X: np.ndarray, Y: np.ndarray, train: np.ndarray, keys: list[str], val: np.ndarray | None):
    """Logistic outputs (BCE, positives up-weighted as hazard_head.train_linear_head), weight decay per output on the
    hold-out. X is standardised in place (statistics of the training rows). Returns (W, b, mean, std, wd per output,
    hold-out AP per output, W_held, b_held): the final weights are fitted on train + hold-out, the held ones on the
    training rows only (for choosing sources and rules on the hold-out)."""
    import torch
    from sklearn.metrics import average_precision_score as ap
    n, d = X.shape
    s1, s2 = np.zeros(d), np.zeros(d)
    tr = np.flatnonzero(train)
    for a in range(0, len(tr), 50000):
        c = X[tr[a:a + 50000]].astype(np.float64)
        s1 += c.sum(0)
        s2 += (c * c).sum(0)
    mean = (s1 / len(tr)).astype(np.float32)
    std = (np.sqrt(np.maximum(s2 / len(tr) - (s1 / len(tr)) ** 2, 0)) + 1e-3).astype(np.float32)
    for a in range(0, n, 50000):
        X[a:a + 50000] -= mean
        X[a:a + 50000] /= std
    xt, yt = torch.from_numpy(X), torch.from_numpy(Y.astype(np.float32))
    torch.set_num_threads(8)
    stats = {}

    def run(rows, wd):
        idx_all = torch.from_numpy(rows)
        pos = yt[idx_all].sum(0)
        pw = ((len(rows) - pos) / pos.clamp(min=1)).clamp(max=200.0)
        stats["pos"], stats["pos_weight"] = [int(v) for v in pos], [float(v) for v in pw]
        torch.manual_seed(0)
        lin = torch.nn.Linear(d, len(keys))
        opt = torch.optim.AdamW(lin.parameters(), lr=1e-2, weight_decay=wd)
        loss = torch.nn.BCEWithLogitsLoss(pos_weight=pw)
        g = torch.Generator().manual_seed(0)
        steps = -(-len(rows) // 4096)
        for _ in range(max(20, -(-3000 // steps))):
            for b in idx_all[torch.randperm(len(rows), generator=g)].split(4096):
                opt.zero_grad()
                loss(lin(xt[b]), yt[b]).backward()
                opt.step()
        return lin.weight.detach().numpy().T.copy(), lin.bias.detach().numpy().copy()

    vi = np.flatnonzero(val)
    held = {wd: run(tr, wd) for wd in WDS}
    aps = {wd: [float(ap(Y[vi, j], X[vi] @ w[:, j] + b[j])) if Y[vi, j].any() else 0.0 for j in range(len(keys))]
           for wd, (w, b) in held.items()}
    best = [max(WDS, key=lambda wd: aps[wd][j]) for j in range(len(keys))]
    final = {wd: run(np.arange(n), wd) for wd in set(best)}
    W = np.column_stack([final[best[j]][0][:, j] for j in range(len(keys))])
    B = np.array([final[best[j]][1][j] for j in range(len(keys))])
    Wh = np.column_stack([held[best[j]][0][:, j] for j in range(len(keys))])
    Bh = np.array([held[best[j]][1][j] for j in range(len(keys))])
    return {"W": W, "b": B, "mean": mean, "std": std, "Wh": Wh, "bh": Bh, "wd": dict(zip(keys, best)),
            "ap_val": {k: aps[best[j]][j] for j, k in enumerate(keys)}, "ap_val_all_wd": {str(wd): dict(zip(keys, a)) for wd, a in aps.items()},
            "pos": stats["pos"], "pos_weight": stats["pos_weight"]}


class Bundle:
    """The variant's head(s): logits for its outputs from raw parts (context pooled per clip)."""

    def __init__(self, direction, context, use4, subs):
        self.direction, self.context, self.use4, self.subs = direction, context, use4, subs  # subs: [(keys, k, fit)]
        self.keys = DIRECTIONS[direction]

    def logits(self, part: Part, held: bool = False) -> np.ndarray:
        out = np.zeros((len(part.hw.row), len(self.keys)), np.float32)
        for keys, k, f in self.subs:
            x = (inputs(part, k, self.use4) - f["mean"]) / f["std"]
            z = x @ (f["Wh"] if held else f["W"]) + (f["bh"] if held else f["b"])
            for j, key in enumerate(keys):
                out[:, self.keys.index(key)] = z[:, j]
        return out

    def save(self, path):
        np.savez(path, **{f"{i}_{n}": v for i, (keys, k, f) in enumerate(self.subs) for n, v in f.items() if isinstance(v, np.ndarray)},
                 meta=json.dumps({"direction": self.direction, "context": self.context, "use4": self.use4,
                                  "subs": [{"keys": keys, "context_windows": k, "wd": f["wd"], "ap_val": f["ap_val"],
                                            "positives": f["pos"], "pos_weight": f["pos_weight"]}
                                           for keys, k, f in self.subs]}))


def train_variant(direction, context, use4=True) -> Bundle:
    parts = training_parts(direction)
    keys = DIRECTIONS[direction]
    groups = ([(keys, 1)] if context == "2s" else [(keys, 2)] if context == "3s_all"
              else [([k for k in keys if k not in LONG], 1), ([k for k in keys if k in LONG], 2)])
    subs = []
    for gk, k in groups:
        cols = [keys.index(x) for x in gk]
        X = np.empty((sum(int(u.sum()) for _, _, u, _ in parts), (211 + 4 * use4) * k), np.float32)
        pos = 0
        for p, _, u, _ in parts:
            ii = np.flatnonzero(u)
            inputs(p, k, use4, ii, X[pos:pos + len(ii)])
            pos += len(ii)
        Y = np.concatenate([y[u][:, cols] for _, y, u, _ in parts])
        val = np.concatenate([v[u] for _, _, u, v in parts])
        t0 = time.time()
        f = fit(X, Y, ~val, gk, val)
        del X
        print(f"    {direction} {context} {'+4' if use4 else 'no4'} {gk} k={k}: {len(Y)} windows, fitted in {time.time() - t0:.0f} s; "
              f"AP {', '.join(f'{x} {f['ap_val'][x]:.3f}' for x in gk)}; wd {f['wd']}; positives {f['pos']}; "
              f"pos_weight {[round(w, 1) for w in f['pos_weight']]}", flush=True)
        subs.append((gk, k, f))
    return Bundle(direction, context, use4, subs)


# ---------------------------------------------------------------------------------------- scoring
def score_windows(bundle, part: Part, extra_heads: dict, held: bool = False):
    """HazardWindows whose logits columns are ALL9 scores (logits, sigmoid applied by probs) for this system:
    head outputs where the variant has them and its source choice says head, else the AudioSet columns / the
    separate components in extra_heads (callables part -> logit)."""
    cols = {}
    z = bundle.logits(part, held) if bundle is not None else None
    direct = part.x211[:, -len(TAGS):]
    out = np.zeros((len(part.hw.row), len(ALL9)), np.float32)
    for j, k in enumerate(ALL9):
        src = (bundle.sources.get(k) if bundle is not None else None) or ("extra" if k in extra_heads else "audioset")
        if src == "head":
            out[:, j] = z[:, bundle.keys.index(k)]
        elif src == "extra":
            out[:, j] = extra_heads[k](part)
        elif k == "adult_cry":
            out[:, j] = part.x4.max(1)
        else:
            out[:, j] = direct[:, [TAGS.index(c) for c in AUDIOSET[k]]].max(1)
    return replace(part.hw, logits=out)


def decide(s, row, rule, t, u):
    from rsed.hazard_eval import kofn
    from strix_fallback import fallback_score
    q = kofn(s >= t, row, tuple(rule))
    return q | (fallback_score(s, row, q) >= u)


def detected(hw, j, rule, t, u):
    from rsed.hazard_eval import event_hits, kofn
    from strix_fallback import fallback_score
    s = hw.probs([j])
    primary, _ = event_hits(s, t, hw, rule)
    r = kofn(s >= t, hw.row, tuple(rule))
    fb, _ = event_hits(fallback_score(s, hw.row, r), u, replace(hw, offset=hw.offset + (rule[1] - 1) * 1.0))
    return primary | fb


def calibrate(hw, j, rule):
    from rsed.hazard_eval import choose_threshold_rule, kofn, stream_hours
    from strix_fallback import calibrate as cal_fb, fallback_score
    s = hw.probs([j])
    hours = float(stream_hours(hw).sum())
    t = choose_threshold_rule(s, hw.row, hours, BUDGET, tuple(rule))
    p = kofn(s >= t, hw.row, tuple(rule))
    return float(t), float(cal_fb(np.zeros_like(p), fallback_score(s, hw.row, p), hw.row, hours, BUDGET))


def calibration_draws(hw):
    """Five 24 h hospital-like draws from the calibration users (6 h per scene, or all of a scene if fewer)."""
    scene = np.array([r.scene for r in hw.rows])
    cal = np.array([calibration_clip(r) for r in hw.rows])
    draws = []
    for seed in range(5):
        rng = np.random.default_rng(seed)
        rows = np.concatenate([rng.permutation(np.flatnonzero((scene == s) & cal))[:24 * 90] for s in HOSPITAL])
        keep = np.zeros(len(hw.rows), bool)
        keep[rows] = True
        draws.append(hw.select_rows(keep))
    return draws


# ------------------------------------------------------------------------------------------ main
def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--variants", nargs="*")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    print("loading evaluation parts", flush=True)
    data = {p: load(p) for p in ["sins_8k_tune_stream_w2_h1_first24h", "sins_8k_test_stream_w2_h1", "sins_8k_test_mix_w2_h1",
                                 "cochl_full_test_stream_w2_h1", "cochl_full_test_mix_w2_h1"]
            + ([] if SMOKE else ["cochl_full_val_stream_w2_h1"]) + ["sins_test", "cochl_test", "train", "baby_train", "laughter_test"]}
    cal_stream = load(E.TRAIN[1])
    cal_stream = cal_stream.select_rows(np.array([r.scene in HOSPITAL and is_cal_user(user(r)) for r in cal_stream.hw.rows]))
    mixr3 = load(E.TRAIN[0])
    data["cal_hosp"], data["mix_r3"] = cal_stream, mixr3
    real = sorted(p.stem[len("feat_real_life__"):] for p in FEAT.glob("feat_real_life__*.npz"))
    for s in real:
        data[f"real_life/{s}"] = load(f"real_life/{s}")
    variants = [(d, c, True) for d in DIRECTIONS for c in CONTEXTS] + [("D3", c, False) for c in CONTEXTS]
    variants += [("baseline", "Strix 2.1", None), ("baseline", "Strix 2.1 + baby head", None),
                 ("baseline", "Strix 2.1 + baby head + 4-logit crying head", None)]
    name_of = lambda v: f"{v[0]}-{v[1]}{'' if v[2] in (True, None) else '-no4'}"  # noqa: E731
    order = [name_of(v) for v in variants]
    variants = [v for v in variants if not a.variants or name_of(v) in a.variants]
    out_dir = OUT / "smoke" if SMOKE else OUT
    (out_dir / "variants").mkdir(parents=True, exist_ok=True)
    # one file per variant (several processes can run disjoint --variants); results.json = all of them
    for v in variants:
        name = name_of(v)
        fname = name.replace(' ', '_').replace('+', 'plus')
        f = out_dir / "variants" / f"{fname}.json"
        if f.exists():
            print(f"{name}: done", flush=True)
            continue
        t0 = time.time()
        print(f"== {name}", flush=True)
        res = evaluate_variant(v, data, real, out_dir / "heads" / f"{fname}.npz")
        res["seconds"] = round(time.time() - t0)
        f.write_text(json.dumps({name: res}, indent=1, default=float) + "\n")
        summary(name, res)
    results = {}
    for f in (out_dir / "variants").glob("*.json"):
        results.update(json.loads(f.read_text()))
    results = {k: results[k] for k in order if k in results}
    (out_dir / "results.json").write_text(json.dumps(results, indent=1, default=float) + "\n")
    if not SMOKE and len(results) == len(order):
        write_report(results)


def baseline_components():
    """Strix 2.1 heads and the separate baby cry head (trained under the Generation 2 data, frozen)."""
    import adult_cry_context as C
    from rsed.hazard_head import LinearHead
    h21 = LinearHead.load(ROOT / "src/rsed/metadata/hazard_models/strix21_heads_int8.npz")
    cry = C.PooledHead(LinearHead.load(ROOT / "src/rsed/metadata/hazard_models/strix21_adult_cry_context3s_int8.npz"), 2)
    baby = LinearHead.load(A.HEADS / "baby_cry/baby_cry_head_int8.npz")
    k7 = list(h21.keys)
    comp = {k: (lambda p, j=k7.index(k): h21.logits(p.x211)[:, j]) for k in k7}
    comp["adult_cry"] = lambda p: cry.scores(p.x211, p.hw.row)
    comp["baby_cry_head"] = lambda p: baby.logits(p.x211)[:, 0]
    cry4 = A.HEADS / "crying_head_cry4_int8.npz"  # Strix 2.1 crying head + the 4 int8 AudioSet outputs (adult_cry_audioset_inputs)
    if cry4.exists():
        c4 = C.PooledHead(LinearHead.load(cry4), 2)
        comp["adult_cry_cry4"] = lambda p: c4.scores(np.hstack([p.x211, p.x4]), p.hw.row)
    return comp


FROZEN_RULES = {"explosion": [1, 1], "glass_break": [2, 3], "scream": [2, 3], "alarm": [3, 4], "baby_cry": [2, 3],
                "siren": [1, 1], "fireworks": [1, 1], "dog_bark": [3, 4], "adult_cry": [2, 2]}
STRIX2_SOURCES = {"explosion": "audioset", "glass_break": "head", "scream": "head", "alarm": "head", "siren": "head",
                  "fireworks": "audioset", "dog_bark": "head"}


def evaluate_variant(v, data, real, save_to: Path | None = None) -> dict:
    from sklearn.metrics import average_precision_score as aps
    from embedding_head_experiment import held
    comp = baseline_components()
    res = {}
    if v[0] == "baseline":
        bundle = None
        extra = {k: comp[k] for k in K7 + ["adult_cry"]}
        if "baby head" in v[1]:
            extra["baby_cry"] = comp["baby_cry_head"]
        if v[1].endswith("4-logit crying head"):
            extra["adult_cry"] = comp["adult_cry_cry4"]
        sources = {**STRIX2_SOURCES}
        extra = {k: f for k, f in extra.items() if sources.get(k, "head") == "head" or k in ("adult_cry", "baby_cry")}
        held_extra = extra
    else:
        bundle = train_variant(*v)
        res["weight_decay"] = {k: f["wd"][k] for keys, _, f in bundle.subs for k in keys}
        res["ap_val"] = {k: f["ap_val"][k] for keys, _, f in bundle.subs for k in keys}
        # head vs AudioSet (Generation 2 rule) on the hold-out windows of the training mixtures / crying parts
        bundle.sources = {}
        for k in bundle.keys:
            alt = AUDIOSET[k]
            if alt == []:
                bundle.sources[k] = "head"
                continue
            p = {"baby_cry": data["baby_train"], "adult_cry": data["train"]}.get(k, data["mix_r3"])
            y, use = _labels(p, k)
            val = np.array([held(user(r)) or (bool(r.hazard) and held(r.event_clip)) for r in p.hw.rows])[p.hw.row] & use
            neg = data["cal_hosp"]  # unseen hospital-like background windows as hold-out negatives
            zh = np.r_[bundle.logits(p, held=True)[val, bundle.keys.index(k)], bundle.logits(neg, held=True)[:, bundle.keys.index(k)]]
            za = np.r_[_audioset(p, k)[val], _audioset(neg, k)]
            yy = np.r_[y[val], np.zeros(len(neg.hw.row))]
            ah, aa = float(aps(yy, zh)), float(aps(yy, za))
            bundle.sources[k] = "head" if ah > aa else "audioset"
            res.setdefault("source_ap", {})[k] = {"head": ah, "audioset": aa, "source": bundle.sources[k]}
        extra = {k: comp[k] for k in ("adult_cry",) if k not in bundle.keys}
        held_extra = extra
    res["sources"] = bundle.sources if bundle is not None else {**STRIX2_SOURCES, "baby_cry": "extra" if "baby head" in v[1] else "audioset", "adult_cry": "extra"}
    if bundle is None:
        res["rules"] = dict(FROZEN_RULES)
        res.update(test_block(None, data, real, extra, res["rules"]))
        return res
    # rules: per hazard on the held-out mixtures, thresholds from the calibration draws (held-out scores)
    res["rules"], res["rule_choice_recall"] = held_recall(bundle, data, held_extra)
    res.update(test_block(bundle, data, real, extra, res["rules"]))
    # diagnostic: the same head with the frozen Strix 2.1 rules and sources (explosion, fireworks = AudioSet),
    # thresholds recalibrated; separates the new head from the new rule / source choice
    chosen = bundle.sources
    bundle.sources = {k: STRIX2_SOURCES.get(k, x) for k, x in chosen.items()}
    _, fr = held_recall(bundle, data, held_extra, FROZEN_RULES)
    res["frozen"] = {"sources": dict(bundle.sources), "rules": dict(FROZEN_RULES), "held_recall": fr,
                     **test_block(bundle, data, real, extra, FROZEN_RULES)}
    bundle.sources = chosen
    if save_to is not None:
        save_to.parent.mkdir(parents=True, exist_ok=True)
        bundle.save(save_to)
    return res


def held_recall(bundle, data, held_extra, fixed: dict | None = None):
    """(rules, recall per hazard): recall of the hazard's held-out mixtures (CochlScene user / event-clip hold-out;
    the held-out head, fitted without them) at the thresholds of the five calibration draws (mean over draws), for
    the best candidate rule (fixed None) or the given rules."""
    from embedding_head_experiment import held
    from rsed.hazard_eval import event_hits, rules as candidate_rules
    from rsed.hazards import by_key
    cal_held = calibration_draws(score_windows(bundle, data["cal_hosp"], held_extra, held=True))
    scored = {}
    rules, recall = {}, {}
    for k in ALL9:
        pn = {"baby_cry": "baby_train", "adult_cry": "train"}.get(k, "mix_r3")
        if pn not in scored:
            scored[pn] = score_windows(bundle, data[pn], held_extra, held=True)
        mixw = scored[pn]
        keep = np.array([held(user(r)) or (bool(r.hazard) and held(r.event_clip)) for r in mixw.rows])
        keep &= np.array([bool(r.hazard) and r.hazard == k for r in mixw.rows]) | np.array([not r.hazard for r in mixw.rows])
        if k in ("baby_cry", "adult_cry"):
            keep &= np.array([bool(r.hazard) for r in mixw.rows])
        mixw = mixw.select_rows(keep)
        j = ALL9.index(k)
        own = np.array([r.hazard == k for r in mixw.rows])
        if not own.any():
            rules[k] = FROZEN_RULES[k]
            continue
        best = None
        for r in ([tuple(fixed[k])] if fixed else candidate_rules(by_key()[k].kind, 1.0)):
            rec = float(np.mean([event_hits(mixw.probs([j]), calibrate(c, j, r)[0], mixw, r)[0][own].mean() for c in cal_held]))
            if best is None or rec > best[1] + 0.005:
                best = (list(r), rec)
        rules[k], recall[k] = best
    return rules, recall


def test_block(bundle, data, real, extra, rules) -> dict:
    """Thresholds (home: SINS 24 h; hospital-like: the five calibration draws) and the reported numbers: SINS test and
    CochlScene Test hospital-like (recall, false alarms, confusions), CochlScene Val false alarms, real-life alerts."""
    from rsed.context.alerts import episode_starts
    from rsed.hazard_eval import stream_hours
    res = {}
    W = {p: score_windows(bundle, data[p], extra) for p in data if not p.startswith("real_life/")}
    envs = {"home": ([W["sins_8k_tune_stream_w2_h1_first24h"]], W["sins_8k_test_stream_w2_h1"], W["sins_8k_test_mix_w2_h1"], W["sins_test"]),
            "hospital": (calibration_draws(W["cal_hosp"]), W["cochl_full_test_stream_w2_h1"], W["cochl_full_test_mix_w2_h1"], W["cochl_test"])}
    bands = ([20, 30], [6, 10, 12], [0])
    for env, (cals, bg, mix, crym) in envs.items():
        keys = np.array([r.hazard for r in mix.rows])
        lev = np.array([r.ebr for r in mix.rows])
        lc = np.array([r.ebr for r in crym.rows])
        n_events = {k: [int(((keys == k) & np.isin(lev, b)).sum()) for b in bands] for k in EIGHT}
        n_events["eight"] = [int((np.isin(keys, EIGHT) & np.isin(lev, b)).sum()) for b in bands]
        n_events["adult_cry"] = [int(np.isin(lc, b).sum()) for b in ([20, 30], [6, 10], [0])]
        runs = []
        for c in cals:
            thr = {k: calibrate(c, ALL9.index(k), rules[k]) for k in ALL9}
            fired = np.stack([decide(bg.probs([j]), bg.row, rules[k], *thr[k]) for j, k in enumerate(ALL9)])
            fa8 = int(episode_starts(fired[:8].any(0), bg.row).sum())
            fa9 = int(episode_starts(fired.any(0), bg.row).sum())
            per = {}
            dets = np.zeros(len(keys), bool)
            for j, k in enumerate(EIGHT):
                det = detected(mix, j, rules[k], *thr[k])
                own = keys == k
                per[k] = [float(det[own & np.isin(lev, b)].mean()) if (own & np.isin(lev, b)).any() else None for b in bands]
                dets |= det & own
            scored = np.isin(keys, EIGHT)
            rec8 = [float(dets[scored & np.isin(lev, b)].mean()) for b in bands]
            dc = detected(crym, ALL9.index("adult_cry"), rules["adult_cry"], *thr["adult_cry"])
            conf = {}
            for src, ev_hw, evk in (("baby", mix, "baby_cry"), ("adult", crym, "adult_cry")):
                inev = (ev_hw.start_s < ev_hw.offset[ev_hw.row] + 2) & (ev_hw.start_s + 2 > ev_hw.onset[ev_hw.row])
                rows_ev = np.array([r.hazard == evk for r in ev_hw.rows])
                loud = np.isin(np.array([r.ebr for r in ev_hw.rows]), [20, 30])
                for k in ("scream", "dog_bark", "baby_cry", "adult_cry"):
                    f = decide(ev_hw.probs([ALL9.index(k)]), ev_hw.row, rules[k], *thr[k]) & inev
                    hit = np.zeros(len(ev_hw.rows), bool)
                    np.logical_or.at(hit, ev_hw.row, f)
                    conf[f"{k}_on_{src}_loud"] = float(hit[rows_ev & loud].mean())
            runs.append({"thr": thr, "fa8": fa8, "fa9": fa9, "recall8": rec8, "per_hazard": per,
                         "adult_cry": [float(dc[np.isin(lc, [20, 30])].mean()), float(dc[np.isin(lc, [6, 10])].mean()),
                                       float(dc[lc == 0].mean())], "conf": conf})
        med = lambda f: float(np.median([f(r) for r in runs]))  # noqa: E731
        res[env] = {"recall8": [med(lambda r, i=i: r["recall8"][i]) for i in range(3)], "fa8": med(lambda r: r["fa8"]),
                    "fa9": med(lambda r: r["fa9"]), "fa9_draws": [r["fa9"] for r in runs],
                    "hours": float(stream_hours(bg).sum()), "n_events": n_events,
                    "per_hazard": {k: [med(lambda r, k=k, i=i: r["per_hazard"][k][i] or 0) for i in range(3)] for k in EIGHT},
                    "adult_cry": [med(lambda r, i=i: r["adult_cry"][i]) for i in range(3)],
                    "conf": {k: med(lambda r, k=k: r["conf"][k]) for k in runs[0]["conf"]},
                    "thresholds": [{k: list(t) for k, t in r["thr"].items()} for r in runs]}
        if env == "hospital":
            thr2 = runs[A.HOSPITAL_DRAW]["thr"]
            res["real_life"] = real_life(bundle, data, real, extra, rules, thr2)
            if SMOKE:
                res["val_fa9"], res["val_hours"] = -1.0, 0.0
            else:
                val = W["cochl_full_val_stream_w2_h1"]
                vf = [int(episode_starts(np.stack([decide(val.probs([j]), val.row, rules[k], *r["thr"][k])
                                                   for j, k in enumerate(ALL9)]).any(0), val.row).sum()) for r in runs]
                res["val_fa9"], res["val_fa9_draws"] = float(np.median(vf)), vf
                res["val_hours"] = float(stream_hours(val).sum())
    return res

def _labels(p: Part, k):
    from rsed.hazard_head import window_labels
    if k in ("baby_cry", "adult_cry"):
        return A.crying_labels({"onset": p.hw.onset, "offset": p.hw.offset, "row": p.hw.row, "start_s": p.hw.start_s})
    y, use = window_labels(replace(p.hw, logits=np.zeros((len(p.hw.row), 1), np.float32)), [k])
    return y[:, 0], use


def _audioset(p: Part, k):
    if AUDIOSET[k] is None:
        return p.x4.max(1)
    return p.x211[:, -len(TAGS):][:, [TAGS.index(c) for c in AUDIOSET[k]]].max(1)


def real_life(bundle, data, real, extra, rules, thr) -> dict:
    from rsed.context.alerts import episode_starts
    out = {}
    crying = [e for e in json.loads((ROOT / f"research/real_life_labels/{A.VTV}.json").read_text())["events"]
              if "khóc" in e["note"].lower()]
    for s in real:
        w = score_windows(bundle, data[f"real_life/{s}"], extra)
        fired = {k: decide(w.probs([j]), w.row, rules[k], *thr[k]) for j, k in enumerate(ALL9)}
        cry = w.probs([ALL9.index("adult_cry")])
        ren = fired["dog_bark"] & (cry >= 0.9)
        fired["dog_bark"] = fired["dog_bark"] & ~ren
        fired["adult_cry"] = fired["adult_cry"] | ren
        anyf = np.any(list(fired.values()), 0)
        on = np.flatnonzero(episode_starts(anyf, w.row))
        o = {"alerts": int(len(on)), "windows": {k: int(v.sum()) for k, v in fired.items() if v.any()}}
        if s == A.VTV:
            st = np.arange(len(anyf)) * 1.0
            o["crying_segments"] = sum(bool(np.any(fired["adult_cry"] & (st < e["end"] + 2) & (st + 2 > e["start"]))) for e in crying)
        out[s] = o
    return out


def summary(name, r):
    h, m = r["home"], r["hospital"]
    print(f"{name}: home 8 loud {h['recall8'][0]:.1%} mid {h['recall8'][1]:.1%} FA {h['fa8']:.0f}->{h['fa9']:.0f} | "
          f"hospital 8 loud {m['recall8'][0]:.1%} mid {m['recall8'][1]:.1%} FA {m['fa8']:.0f}->{m['fa9']:.0f} {m['fa9_draws']} | "
          f"val FA {r['val_fa9']:.0f} | baby home {h['per_hazard']['baby_cry'][0]:.0%}/{h['per_hazard']['baby_cry'][1]:.0%} "
          f"hosp {m['per_hazard']['baby_cry'][0]:.0%}/{m['per_hazard']['baby_cry'][1]:.0%} | adult home {h['adult_cry'][0]:.0%}/"
          f"{h['adult_cry'][1]:.0%} hosp {m['adult_cry'][0]:.0%}/{m['adult_cry'][1]:.0%} | VTV crying "
          f"{r['real_life'].get(A.VTV, {}).get('crying_segments')}/7 | rules {r['rules']}", flush=True)
    if "frozen" in r:
        q = r["frozen"]
        h, m = q["home"], q["hospital"]
        print(f"  frozen Strix 2.1 rules/sources: home 8 loud {h['recall8'][0]:.1%} mid {h['recall8'][1]:.1%} FA {h['fa8']:.0f}->{h['fa9']:.0f} | "
              f"hospital 8 loud {m['recall8'][0]:.1%} mid {m['recall8'][1]:.1%} FA {m['fa8']:.0f}->{m['fa9']:.0f} | val FA {q['val_fa9']:.0f} | "
              f"held-out recall mean 9 {np.mean(list(q['held_recall'].values())):.3f}", flush=True)


VAL_FA_MAX = 7  # Poisson 95 % bound of the budget over the Val hours (0.5625 / h x 6.5 h = 3.7 expected)


def selected(results) -> str | None:
    """Pre-registered (written before run 2's numbers): among the trained variants with their own (held-out chosen)
    rules, the highest held-out recall mean 9 with CochlScene Val hospital-like false alarms <= VAL_FA_MAX. No test."""
    ok = [n for n, r in results.items() if "rule_choice_recall" in r and r["val_fa9"] <= VAL_FA_MAX]
    return max(ok, key=lambda n: np.mean([results[n]["rule_choice_recall"][k] for k in ALL9])) if ok else None


def write_report(results):
    names = list(results)
    win = selected(results)
    any_r = results[names[0]]
    ne = {env: any_r[env]["n_events"] for env in ("home", "hospital")}
    L = ["# Generation 3 heads: 7 hazards + baby cry + adult crying, 2 s / 3 s context, 4 new AudioSet inputs", "",
         "Produced by `scripts/gen3_heads.py` on the features of `scripts/gen3_features.py` (protocol in its docstring). "
         "Medians over the five hospital-like calibration draws; home = SINS 24 h. Loud = +20/+30 dB, mid = +6/+10 dB "
         "(+12 scream), FA = alert episodes of the 8 hazards → with adult crying (9). Test numbers (SINS test, CochlScene "
         "Test hospital-like, VTV) are reported, never used to choose.", "",
         f"Test events (loud / mid): home 8 hazards {ne['home']['eight'][0]} / {ne['home']['eight'][1]}, baby cry "
         f"{ne['home']['baby_cry'][0]} / {ne['home']['baby_cry'][1]}, adult crying {ne['home']['adult_cry'][0]} / "
         f"{ne['home']['adult_cry'][1]} ({any_r['home']['hours']:.1f} h of background); hospital-like 8 hazards "
         f"{ne['hospital']['eight'][0]} / {ne['hospital']['eight'][1]}, baby cry {ne['hospital']['baby_cry'][0]} / "
         f"{ne['hospital']['baby_cry'][1]}, adult crying {ne['hospital']['adult_cry'][0]} / {ne['hospital']['adult_cry'][1]} "
         f"({any_r['hospital']['hours']:.1f} h). With a few dozen events per class one event moves a class's recall by "
         "several points; false alarm counts are Poisson (about 3.7 expected per 6.5 h at the budget).", "",
         f"**Selection rule (fixed before run 2):** among the trained variants with their own rules, the highest held-out "
         f"recall mean 9 with CochlScene Val hospital-like FA ≤ {VAL_FA_MAX}. Selected: **{win}**. The frozen-rules "
         "table is a diagnostic (same heads, the Strix 2.1 rules and sources), not used to choose.", ""]

    def table(title, get):
        out = [title, "", "| Variant | Home 8 loud / mid | Home FA 8→9 | Hospital 8 loud / mid | Hospital FA 8→9 | Val FA | "
               "Baby cry home / hosp (loud, mid) | Adult crying home / hosp (loud, mid) | Scream on baby (home / hosp) | VTV crying |",
               "|---|---|---|---|---|---|---|---|---|---|"]
        for n in names:
            r = get(results[n])
            if r is None:
                continue
            h, m = r["home"], r["hospital"]
            b, c = h["per_hazard"]["baby_cry"], m["per_hazard"]["baby_cry"]
            out.append(f"| {n} | {h['recall8'][0]:.1%} / {h['recall8'][1]:.1%} | {h['fa8']:.0f} → {h['fa9']:.0f} | "
                       f"{m['recall8'][0]:.1%} / {m['recall8'][1]:.1%} | {m['fa8']:.0f} → {m['fa9']:.0f} | {r['val_fa9']:.0f} | "
                       f"{b[0]:.0%}, {b[1]:.0%} / {c[0]:.0%}, {c[1]:.0%} | {h['adult_cry'][0]:.0%}, {h['adult_cry'][1]:.0%} / "
                       f"{m['adult_cry'][0]:.0%}, {m['adult_cry'][1]:.0%} | {h['conf']['scream_on_baby_loud']:.0%} / "
                       f"{m['conf']['scream_on_baby_loud']:.0%} | {r['real_life'].get(A.VTV, {}).get('crying_segments')}/7 |")
        return out + [""]
    picks = {d: selected({n: r for n, r in results.items() if n.startswith(d + "-") and not n.endswith("no4")}) for d in DIRECTIONS}
    L += [f"The same rule inside each direction picks: " + ", ".join(f"{d} → {w}" for d, w in picks.items()) + "."]
    L += table("## One variant per direction (same rule inside each direction) next to the baselines",
               lambda r: r if any(results.get(w) is r for w in picks.values()) or "rule_choice_recall" not in r else None)
    L += ["Notes:", "",
          "* The baselines' heads (Generation 2 / Strix 2.1) were trained on 150,000 random CochlScene Train windows of "
          "every user, including this protocol's calibration users, and on mixtures of every user: their hospital-like "
          "thresholds are calibrated on audio the heads were trained on, which tilts the hospital-like columns toward "
          "them. Home (SINS) is the clean baseline vs Generation 3 comparison.",
          "* Every output is an independent logistic regression on the same inputs; each head's standardisation folds into "
          "its weights (W/std, b - (mean/std)·W). Any set of outputs (separately or jointly trained, 2 s or 3 s) ships as "
          "one linear layer over [x_t, mean(x_t-1, x_t)] with zero rows for the 2 s columns (checked on D3-3s_long: 430 × 9, "
          "max logit difference 1e-5). Joint training only changes which negatives each column sees.",
          "* The frozen-rules diagnostic shows that re-choosing the rules on the hospital-like hold-out costs recall at "
          "home (D0-2s 72.6 % own rules vs 75.4 % frozen, D0-3s_long 72.4 % vs 76.9 %, baseline 76.6 %); the remaining "
          "head gap is mostly at mid level.",
          "* Weight decay: with the grid extended the hold-out AP picks the new top value (0.1) for most outputs, but "
          "D0-2s home recall fell from 74.2 % (run 1, 0.01) to 72.6 %: hold-out AP does not track SINS here.",
          "* pos_weight hits its 200 clamp on every output (negative/positive ratios about 290-1700 with all 517k "
          "background windows); the Generation 2 trainer, with 150k background windows, was clamped less.",
          "* The same variant moved by up to about 3 points between run 1 and run 2 (e.g. D3-3s_long home 72.5 % → "
          "75.4 %), so 2-3 point gaps between variants are within training / choice noise.", ""]
    L += table("## Each variant with its own rules and sources (chosen on the hold-out)", lambda r: r)
    L += table("## Diagnostic: the same heads with the frozen Strix 2.1 rules and sources (explosion, fireworks = "
               "AudioSet), thresholds recalibrated; baselines repeated for comparison",
               lambda r: r.get("frozen") or (r if "rule_choice_recall" not in r else None))
    L += ["## Per-hazard loud recall (home / hospital), own rules", "", "| Variant | " + " | ".join(EIGHT) + " |", "|---|" + "---|" * len(EIGHT)]
    for n in names:
        r = results[n]
        L.append(f"| {n} | " + " | ".join(f"{r['home']['per_hazard'][k][0]:.0%} / {r['hospital']['per_hazard'][k][0]:.0%}" for k in EIGHT) + " |")
    L += ["", "## Selection numbers (no test data)", "",
          "Hold-out average precision of the head outputs (CochlScene user / event-clip hold-out, head refitted without "
          "it); held-out recall = recall of the held-out mixtures (all levels, 0 to +30 dB) at the thresholds of the five "
          "calibration draws (held-out head), with the rule chosen on it (own) or the frozen Strix 2.1 rules; CochlScene "
          "Val hospital-like false alarms (9 hazards). AP mean 7 = the 7 hazards every variant trains, on the variant's own "
          "hold-out windows (D1-D3 add their crying mixtures' hold-out as extra negatives), so it compares contexts "
          "within a direction, not directions; the held-out recall uses the same mixtures, thresholds and calibration "
          "windows in every variant. Where a variant has no head for baby cry (AudioSet output 23) or adult crying (the "
          "frozen Strix 2.1 crying head, trained on every crying clip, so its held-out recall is optimistic) the AP "
          "column is empty. Baselines use their frozen rules and were trained on the hold-out, so they have no held-out numbers.", "",
          "| Variant | AP mean 7 | AP baby cry | AP adult crying | Held-out recall mean 9 (own rules) | baby cry | adult crying | Held-out recall mean 9 (frozen rules) | Val FA own / frozen |",
          "|---|---|---|---|---|---|---|---|---|"]
    for n in names:
        r = results[n]
        apv, rc, fz = r.get("ap_val", {}), r.get("rule_choice_recall", {}), r.get("frozen", {})
        f = lambda d, k: f"{d[k]:.3f}" if k in d else ""  # noqa: E731
        cells = [f"{np.mean([apv[k] for k in K7]):.3f}" if apv else "", f(apv, "baby_cry"), f(apv, "adult_cry"),
                 f"{np.mean([rc[k] for k in ALL9]):.3f}" if rc else "", f(rc, "baby_cry"), f(rc, "adult_cry"),
                 f"{np.mean([fz['held_recall'][k] for k in ALL9]):.3f}" if fz else "",
                 f"{r['val_fa9']:.0f}" + (f" / {fz['val_fa9']:.0f}" if fz else "")]
        L.append(f"| {'**' + n + '**' if n == win else n} | " + " | ".join(cells) + " |")
    L += ["", f"Weight decay grid {list(WDS)}; per output choices, positives and pos_weight (clamped at 200) are in "
          "results.json and heads/<variant>.npz (meta)."]
    (OUT / "README.md").write_text("\n".join(L) + "\n")

if __name__ == "__main__":
    main()
