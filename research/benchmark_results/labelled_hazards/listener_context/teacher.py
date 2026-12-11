"""Teacher listeners with and without history (step 1 of the teacher-student plan).

Question: at the same false-alarm budget, does a stronger listener recover real hazard events that Strix misses, and
does 10 s of causal history (the current 2 s window plus the 8 before it) add to that?

Arms. One network for every trained arm; only the backbone and the number of windows it sees differ:
    dymn20_2s    dymn20 (FP32) pooled embedding of the current 2 s window (1920 values)
    dymn20_10s   the same embedding of the current window and the 8 before it: 10 s of audio ending now
    mn04_2s      Strix's feature vector in FP32: MN04 pooled blocks b5 b11 b13 b15 and Strix 3.6's 29 AudioSet logits
    mn04_10s     the same with 10 s of history (diagnostic: the backbone the ESP32 student would keep)
    strix_3.6    Strix 3.6 as frozen: its INT8 features, its heads and its k-of-n rules (current Strix)
The network: per window LayerNorm-free standardisation, Linear(D, 256) + GELU + dropout, a GRU cell run over the
windows it sees (oldest first; missing history before the start of a recording is skipped), and a linear read-out of
[current window, GRU state] to the 8 hazards. With one window the GRU sees only the current window, so the 2 s and
10 s arms have the same parameters. Every arm then gets the zero-shot study's decision layer (threshold per hazard
at 1 and 2 alarms/day/hazard on the hospital-like device draw, k-of-n rule; no fallback, early alert, relabelling).

Training data (development only, as Strix's heads): CochlScene Train hazard mixtures (all 7,656 rows, background-only
rows included), a fixed sample of whole CochlScene Train background clips (about Strix's 150,000 background windows,
leaving out the five hospital-like calibration draws and clips a listener heard a real hazard in), the adult crying,
laughter and baby crying mixtures. SINS is not trained on: its tune days are the home calibration, as for Strix.
A window is positive for its event's hazard when it overlaps the event by >= 0.2 s; windows touching an event by
less, and windows of events Strix does not detect (gunshot, fire, shout/yell), are left out of the loss; the
adult crying output ignores mixtures built from a clip reviewed as adult crying (as Strix's adult crying head).
The hold-out (1 in 5 users and event clips, rsed.build.splits) is never trained on: it stops training and chooses the
k-of-n rules.

Phases (run from the repository root):
    plan      rows and windows per part
    extract   render each part once, cache dymn20 and MN04 FP32 embeddings + logits (alignment and MN04 parity
              against the cached tables are asserted)
    real      the same for the 98 real recordings
    train     3 seeds per arm
    score     every arm's per-window hazard logits on every part (per seed)
    strix     Strix 3.6's score sources on every part from its cached INT8 features (and a parity check of the real
              recordings against its stored real-life runs)
    linear    Strix's head recipe on the dymn20 and MN04 FP32 feature vectors (linear.py)
    analyse   rules, calibration, tests, contrasts, results.json (listener_context/analyse.py)
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "zero_shot_listener"))

from rsed.build import data  # noqa: E402
from rsed.build.splits import held_row  # noqa: E402
from rsed.hazards.mixtures import EVENT_ROOTS, HazardWindows, MixRow  # noqa: E402

import study as zs  # noqa: E402  (zero_shot_listener/study.py)

KEYS, LABEL_MAP, hazard_of, save_json = zs.KEYS, zs.LABEL_MAP, zs.hazard_of, zs.save_json
WORK = Path("results/listener_context")
DRAWS_FILE = zs.WORK / "hospital_draws.json"  # the five 24 h hospital-like draws, as the build draws them
TAGGERS = ("dymn20", "mn04")
CONTEXT = 9  # windows the 10 s arms see: the current 2 s window and the 8 before it (hop 1 s)
ARMS = {"dymn20_2s": ("dymn20", 1), "dymn20_10s": ("dymn20", CONTEXT),
        "mn04_2s": ("mn04", 1), "mn04_10s": ("mn04", CONTEXT)}
# the same arms trained on the realistic sequences (sequences.py) instead of the 10 s mixtures
SEQ_ARMS = {"dymn20_2s_seq": ("dymn20", 1), "dymn20_10s_seq": ("dymn20", CONTEXT),
            "mn04_2s_seq": ("mn04", 1), "mn04_10s_seq": ("mn04", CONTEXT)}
ALL_ARMS = {**ARMS, **SEQ_ARMS}
SEEDS = (0, 1, 2)
TRAIN_PARTS = ("train_mix", "train_bg", "dev_cry", "dev_laugh", "dev_baby")
OUT_OF_SCOPE = {"gunshot", "fire", "shout_yell"}  # mixture events of hazards Strix does not detect: left out
LABEL_OVERLAP_S = data.LABEL_OVERLAP_S
BACKGROUND_CLIPS = 16667  # whole 10 s CochlScene Train clips (9 windows each): about Strix's 150,000 windows
STRIX = "strix_3.6"
STRIX_CACHE = Path("results/strix_full_audioset")  # Strix 3.6's INT8 features (wide graph: every logit it outputs)

PARTS = {
    # development: training, the hold-out of these rows stops training and chooses rules
    "train_mix": ("table", data.TRAIN_MIX),
    "train_bg": ("table", data.TRAIN_STREAM),
    "dev_cry": ("crying", "train"),
    "dev_laugh": ("crying", "laughter_train"),
    "dev_baby": ("crying", "baby_train"),
    # calibration
    "hosp_cal": ("table", data.TRAIN_STREAM),
    "home_cal": ("table", data.SINS_PARTS["home_cal"]),
    # tests
    "hosp_val": ("table", data.VAL_STREAM),
    "test_bg": ("table", zs.COCHL_TEST_STREAM),
    "test_mix": ("table", zs.COCHL_TEST_MIX),
    "test_cry": ("crying", "cochl_test"),
    "home_bg": ("table", data.SINS_PARTS["home_bg"]),
    "home_mix": ("table", data.SINS_PARTS["home_mix"]),
    "home_cry": ("crying", "sins_test"),
}


# ---------------------------------------------------------------------------------------------- windows
def full_windows(name: str) -> tuple[HazardWindows, bool]:
    """The whole window table of a part's source (no logits) and whether it is band-limited to 8 kHz."""
    kind, part = PARTS[name]
    if kind == "crying":
        rows = json.loads((data.CRYING / f"{part}_rows.json").read_text())
        with np.load(data.CRYING / f"{part}.npz") as z:
            row, start, onset, offset = (z[k] for k in ("row", "start_s", "onset", "offset"))
        hw = HazardWindows(np.zeros((len(row), 0), np.float16), row, start, onset, offset,
                           [MixRow(**r) for r in rows], {"window_seconds": 2.0, "hop_seconds": 1.0, "part": part})
        return hw, part in data.EIGHT_K_PARTS
    with np.load(data.window_table(part), allow_pickle=False) as z:
        meta = json.loads(str(z["meta_json"]))
        hw = HazardWindows(np.zeros((len(z["row"]), 0), np.float16), z["row"], z["start_s"], z["onset"], z["offset"],
                           [MixRow(**r) for r in json.loads(str(z["rows_json"]))], {**meta, "part": part})
    return hw, meta["bandwidth"] == "8k"


def draw_keys() -> list[set[str]]:
    return [set(d) for d in json.loads(DRAWS_FILE.read_text())]


def selected_rows(name: str, hw: HazardWindows) -> np.ndarray:
    """(N,) bool: the rows of a part this study reads."""
    if name == "train_bg":
        calibration = set().union(*draw_keys())
        heard = data.background_hazard_clips(data.BACKGROUND_REVIEW)
        eligible = np.flatnonzero([r.bg_key not in calibration and r.bg_key not in heard for r in hw.rows])
        keep = np.zeros(len(hw.rows), bool)
        keep[np.random.default_rng(0).choice(eligible, BACKGROUND_CLIPS, replace=False)] = True
        return keep
    if name in ("train_mix", "dev_laugh"):
        return np.ones(len(hw.rows), bool)
    if name == "hosp_cal":
        wanted = set().union(*draw_keys())
        return np.array([r.bg_key in wanted for r in hw.rows])
    return zs.selected_rows(name, hw)  # hosp_val, test and home parts, crying parts: as the zero-shot study


def windows(name: str) -> HazardWindows:
    """The selected rows of a part with their windows (no logits)."""
    hw, _ = full_windows(name)
    return hw.select_rows(selected_rows(name, hw))


# ---------------------------------------------------------------------------------------------- extraction
class Embedder:
    """A tagger whose `features` gives the logits and the embedding this study trains on (stored as "embedding").

    dymn20: the pooled output of its last convolution (the input of its AudioSet classifier). MN04: its pooled blocks
    b5 b11 b13 b15, the block values of Strix's feature vector (the logits are kept apart)."""

    def __init__(self, tagger):
        self.tagger = tagger
        self.name, self.checkpoint_sha256 = tagger.name, tagger.checkpoint_sha256

    @property
    def device(self):
        return self.tagger.device

    @property
    def precision_tag(self):
        return self.tagger.precision_tag

    def features(self, x):
        if hasattr(self.tagger, "extractor"):
            out = self.tagger.extractor.forward(x)
            logits, emb = out["logits"], out["blocks"]
        else:
            logits, emb = self.tagger(x)
        return {"logits": logits, "blocks": emb, "clf1": emb[:, :0]}


EMBEDDING_DIMS = {"dymn20": 1920, "mn04": 192}


def tagger_file(tagger: str, name: str) -> Path:
    return WORK / "windows" / tagger / f"{name}.npz"


def load_embedders() -> list[Embedder]:
    from rsed.taggers import load_tagger
    return [Embedder(load_tagger(n, "cuda", None, "fp32")) for n in TAGGERS]


def mn04_parity(name: str, keep_windows: np.ndarray, got: HazardWindows) -> dict:
    """Fresh MN04 logits against the MN04 FP32 logits cached when the part was first rendered."""
    kind, part = PARTS[name]
    if kind == "crying":
        with np.load(data.CRYING / f"{part}.npz") as z:
            if z["audioset_fp32"].shape[1] != 527:
                return {"cached": f"audioset_fp32 has {z['audioset_fp32'].shape[1]} columns"}
            cached = z["audioset_fp32"][keep_windows]
    else:
        with np.load(data.window_table(part), allow_pickle=False) as z:
            cached = z["logits"][keep_windows]
    diff = np.abs(cached.astype(np.float32) - got.logits.astype(np.float32))
    return dict(max_abs=float(diff.max()), mean_abs=float(diff.mean()), windows_over_0p05=int((diff.max(1) > 0.05).sum()))


def extract_part(name: str, embedders: list[Embedder], workers: int, limit: int | None = None) -> dict:
    from rsed.hazards.mixtures import extract
    hw, eight_k = full_windows(name)
    keep = selected_rows(name, hw)
    if limit is not None:
        keep &= np.cumsum(keep) <= limit
    ref = hw.select_rows(keep)
    bw = "8k" if eight_k else "full"
    t0 = time.time()
    out = extract(embedders, ref.rows, EVENT_ROOTS, bandwidths=[bw], window_seconds=2.0, hop_seconds=1.0,
                  batch_size=8, max_windows=256, num_workers=workers, progress=True, embeddings=True,
                  extra_meta={"part": hw.meta["part"], "study_part": name})
    report = dict(rows=len(ref.rows), windows=len(ref.row), seconds=round(time.time() - t0, 1))
    for e in embedders:
        got = out[(e.name, bw)]
        if got.meta["errors"]:
            raise RuntimeError(f"{name}: {len(got.meta['errors'])} rows failed to render")
        np.testing.assert_array_equal(got.row, ref.row, err_msg=f"{name}: window rows differ from the table")
        np.testing.assert_array_equal(got.start_s, ref.start_s, err_msg=f"{name}: window starts differ")
        np.testing.assert_allclose(got.onset, ref.onset, atol=2e-5, equal_nan=True, err_msg=f"{name}: onsets")
        np.testing.assert_allclose(got.offset, ref.offset, atol=2e-5, equal_nan=True, err_msg=f"{name}: offsets")
        emb = got.extra["blocks"]
        assert emb.shape[1] == EMBEDDING_DIMS[e.name], (e.name, emb.shape)
        got.extra = {"embedding": emb}
        if limit is None:
            got.save(tagger_file(e.name, name))
    if limit is None:
        report["mn04_parity"] = mn04_parity(name, keep[hw.row], out[("mn04", bw)])
    return report


def extract_real(embedders: list[Embedder]) -> dict:
    """Embeddings and logits of every 2 s window (hop 1 s) of the real recordings, int16 audio / 32768."""
    import torch
    from rsed.audio import tile_starts
    from rsed.recordings import RecordingStore
    store = RecordingStore.named()
    slugs = [s for s in store.slugs() if store.labels_of(s) is not None]
    got = {e.name: {"logits": [], "embedding": []} for e in embedders}
    index, n, t0 = {}, 0, time.time()
    with torch.inference_mode():
        for slug in slugs:
            pcm = store.pcm(slug)
            starts = tile_starts(len(pcm), 64000, 32000)
            assert [s / 32000 for s in starts] == store.window_starts(slug, 2, 1)
            segs = np.zeros((len(starts), 64000), np.float32)
            for i, s in enumerate(starts):
                seg = pcm[s:s + 64000]
                segs[i, :len(seg)] = seg.astype(np.float32) / 32768.0
            x = torch.from_numpy(segs).cuda()
            for e in embedders:
                parts = [e.features(x[k:k + 128]) for k in range(0, len(x), 128)]
                for key, out in (("logits", "logits"), ("blocks", "embedding")):
                    got[e.name][out].append(torch.cat([p[key] for p in parts]).float().cpu().numpy().astype(np.float16))
            index[slug] = [n, n + len(starts)]
            n += len(starts)
    for e in embedders:
        path = tagger_file(e.name, "real")
        path.parent.mkdir(parents=True, exist_ok=True)
        np.savez(path, logits=np.concatenate(got[e.name]["logits"]), embedding=np.concatenate(got[e.name]["embedding"]),
                 index=json.dumps(index))
    return dict(recordings=len(slugs), windows=n, seconds=round(time.time() - t0, 1))


def run_extract(parts: list[str], workers: int, limit: int | None) -> None:
    from rsed.memguard import start_memory_guard
    start_memory_guard(6500)
    if not DRAWS_FILE.exists():
        raise SystemExit(f"{DRAWS_FILE} missing: run the zero-shot study's extract (it draws the calibration days)")
    embedders = load_embedders()
    log_path = WORK / "extract_log.json"
    log = json.loads(log_path.read_text()) if log_path.exists() and limit is None else {}
    for name in parts:
        if limit is None and all(tagger_file(t, name).exists() for t in TAGGERS):
            print(f"cached: {name}", flush=True)
            continue
        report = extract_part(name, embedders, workers, limit)
        print(name, report, flush=True)
        if limit is None:
            log[name] = report
            save_json(log_path, log)
        else:
            print(f"smoke {name}: {report['windows'] / report['seconds']:.1f} windows/s", flush=True)


def plan() -> None:
    total = 0
    for name in PARTS:
        hw, eight_k = full_windows(name)
        keep = selected_rows(name, hw)
        w = int(keep[hw.row].sum())
        total += w
        print(f"{name:10s} {PARTS[name][1]:40s} {'8k' if eight_k else 'full':4s} rows {int(keep.sum()):6d} "
              f"windows {w:7d}", flush=True)
    print(f"total windows {total}")


# ---------------------------------------------------------------------------------------------- inputs and labels
def strix_logit_columns() -> list[int]:
    """The 29 AudioSet logits of Strix 3.6's feature vector (direct, crying-like extra and the 6 added ones)."""
    meta = json.loads((Path("src/rsed/metadata/detectors") / STRIX / "features.json").read_text())
    return list(meta["direct_audioset_classes"]) + list(meta["extra_audioset_classes"]) + \
        list(meta["additional_audioset_classes"])


def part_inputs(tagger: str, name: str) -> tuple[HazardWindows, np.ndarray]:
    """(windows, (W, D) float16 inputs) of a part: dymn20 its embedding, mn04 [blocks | Strix's 29 logits]."""
    if name == "real":
        z = np.load(tagger_file(tagger, "real"))
        emb, logits = z["embedding"], z["logits"]
        hw = None
    else:
        hw = HazardWindows.load(tagger_file(tagger, name))
        emb, logits = hw.extra.pop("embedding"), hw.logits
        hw.logits = np.zeros((len(hw.row), 0), np.float16)
    x = emb if tagger == "dymn20" else np.hstack([emb, logits[:, strix_logit_columns()]])
    return hw, np.ascontiguousarray(x, dtype=np.float16)


def context_index(row: np.ndarray, k: int) -> np.ndarray:
    """(W, k) indices of each window's k most recent windows of its row (oldest first, the window itself last); -1
    before the row's first window. Windows of a row must be contiguous and in time order."""
    row = np.asarray(row)
    idx = np.arange(len(row))
    first = np.r_[0, np.flatnonzero(row[1:] != row[:-1]) + 1] if len(row) else np.zeros(0, int)
    start_of = np.repeat(first, np.diff(np.r_[first, len(row)]))
    c = idx[:, None] - np.arange(k - 1, -1, -1)[None, :]
    return np.where(c >= start_of[:, None], c, -1)


def labels(name: str, hw: HazardWindows) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(y (W, 8) uint8, mask (W, 8) bool: entries in the loss, held (W,) bool: in the hold-out)."""
    key = np.array([hazard_of(r) for r in hw.rows])[hw.row]
    on, off = hw.onset[hw.row], hw.offset[hw.row]
    has = (key != "") & np.isfinite(on)
    ov = np.where(has, np.minimum(hw.start_s + 2.0, off) - np.maximum(hw.start_s, on), -np.inf)
    y = np.zeros((len(hw.row), len(KEYS)), np.uint8)
    for j, k in enumerate(KEYS):
        y[(key == k) & (ov >= LABEL_OVERLAP_S), j] = 1
    mask = np.ones(y.shape, bool)
    mask[has & (ov > 0) & (ov < LABEL_OVERLAP_S)] = False  # touches its event: ambiguous
    mask[has & (ov > 0) & np.isin(key, list(OUT_OF_SCOPE))] = False
    if name == "train_mix":
        review = data.reviewed_crying_clips()
        crying_clip = np.array([bool(r.hazard) and r.event_clip in review for r in hw.rows])
        mask[crying_clip[hw.row], KEYS.index("adult_cry")] = False
    held = np.array([held_row(r) for r in hw.rows])[hw.row]
    return y, mask, held


# ---------------------------------------------------------------------------------------------- the network
def make_head(d: int, hidden: int = 256, dropout: float = 0.2):
    import torch
    from torch import nn

    class Head(nn.Module):
        def __init__(self):
            super().__init__()
            self.enc = nn.Sequential(nn.Linear(d, hidden), nn.GELU(), nn.Dropout(dropout))
            self.cell = nn.GRUCell(hidden, hidden)
            self.out = nn.Sequential(nn.Dropout(dropout), nn.Linear(2 * hidden, len(KEYS)))

        def forward(self, x, valid):
            """x (B, K, D) standardised inputs (oldest first), valid (B, K) bool (the last is the current window)."""
            e = self.enc(x)
            h = e.new_zeros(e.shape[0], e.shape[2])
            for t in range(e.shape[1]):
                h = torch.where(valid[:, t, None], self.cell(e[:, t], h), h)
            return self.out(torch.cat([e[:, -1], h], 1))

    return Head()


class Batches:
    """Inputs on the GPU (float16), gathered with their context per batch, standardised."""

    def __init__(self, x: np.ndarray, ctx: np.ndarray, mean: np.ndarray, std: np.ndarray, k: int):
        import torch
        self.x = torch.from_numpy(x).cuda()
        self.ctx = torch.from_numpy(ctx[:, -k:]).cuda()
        self.mean = torch.from_numpy(mean).cuda()
        self.std = torch.from_numpy(std).cuda()

    def __call__(self, idx):
        import torch
        c = self.ctx[idx]
        valid = c >= 0
        xb = (self.x[c.clamp(min=0)].float() - self.mean) / self.std
        return torch.where(valid[..., None], xb, torch.zeros((), device=xb.device)), valid


def run_model(model, batches: Batches, n: int, size: int = 4096) -> np.ndarray:
    import torch
    model.eval()
    out = []
    with torch.inference_mode():
        for a in range(0, n, size):
            idx = torch.arange(a, min(a + size, n), device="cuda")
            out.append(model(*batches(idx)).float().cpu().numpy())
    return np.concatenate(out) if out else np.zeros((0, len(KEYS)), np.float32)


def training_data(tagger: str):
    xs, ys, ms, hs, cs, base, report = [], [], [], [], [], 0, {}
    for name in TRAIN_PARTS:
        hw, x = part_inputs(tagger, name)
        y, m, h = labels(name, hw)
        c = context_index(hw.row, CONTEXT)
        cs.append(np.where(c >= 0, c + base, -1))
        xs.append(x), ys.append(y), ms.append(m), hs.append(h)
        report[name] = dict(windows=len(y), held=int(h.sum()), positives={k: int((y[:, j] & m[:, j]).sum())
                                                                          for j, k in enumerate(KEYS)})
        base += len(y)
    return np.concatenate(xs), np.concatenate(ys), np.concatenate(ms), np.concatenate(hs), np.concatenate(cs), report


def held_ap(z: np.ndarray, y: np.ndarray, m: np.ndarray) -> dict[str, float]:
    from sklearn.metrics import average_precision_score
    out = {}
    for j, k in enumerate(KEYS):
        sel = m[:, j]
        if y[sel, j].any():
            out[k] = float(average_precision_score(y[sel, j], z[sel, j]))
    return out


def train_arm(arm: str, seed: int, x, y, m, held, ctx, max_epochs: int = 40, patience: int = 6, batch: int = 512,
              lr: float = 1e-3, weight_decay: float = 1e-2) -> tuple[dict, dict]:
    import torch
    import torch.nn.functional as F
    tagger, k = ALL_ARMS[arm]
    train = ~held & m.any(1)
    rows = np.flatnonzero(train)
    s1, s2 = np.zeros(x.shape[1]), np.zeros(x.shape[1])
    for a in range(0, len(rows), 20000):  # float64 moments in chunks (a float64 copy of x would not fit in memory)
        c = x[rows[a:a + 20000]].astype(np.float64)
        s1 += c.sum(0)
        s2 += (c * c).sum(0)
    mean = s1 / len(rows)
    std = (np.sqrt(np.maximum(s2 / len(rows) - mean * mean, 0)) + 1e-3).astype(np.float32)
    mean = mean.astype(np.float32)
    batches = Batches(x, ctx, mean, std, k)
    yt, mt = torch.from_numpy(y.astype(np.float32)).cuda(), torch.from_numpy(m).cuda()
    pos = (y.astype(np.float64) * m)[train].sum(0)
    neg = ((1 - y.astype(np.float64)) * m)[train].sum(0)
    pw = torch.from_numpy(np.minimum(neg / np.maximum(pos, 1), 200.0).astype(np.float32)).cuda()
    torch.manual_seed(seed)
    model = make_head(x.shape[1]).cuda()
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=weight_decay)
    train_idx = torch.from_numpy(np.flatnonzero(train)).cuda()
    val = np.flatnonzero(held & m.any(1))
    g = torch.Generator(device="cpu").manual_seed(seed)
    best, best_ap, bad, history = None, -1.0, 0, []
    t0 = time.time()
    for epoch in range(max_epochs):
        model.train()
        total, steps = 0.0, 0
        for b in torch.randperm(len(train_idx), generator=g).split(batch):
            idx = train_idx[b.cuda()]
            z = model(*batches(idx))
            w = mt[idx].float()
            loss = (F.binary_cross_entropy_with_logits(z, yt[idx], pos_weight=pw, reduction="none") * w).sum() / w.sum()
            opt.zero_grad()
            loss.backward()
            opt.step()
            total, steps = total + float(loss), steps + 1
        model.eval()
        zv = np.zeros((len(val), len(KEYS)), np.float32)
        with torch.inference_mode():
            for a in range(0, len(val), 4096):
                idx = torch.from_numpy(val[a:a + 4096]).cuda()
                zv[a:a + 4096] = model(*batches(idx)).float().cpu().numpy()
        aps = held_ap(zv, y[val], m[val])
        ap = float(np.mean(list(aps.values())))
        history.append(dict(epoch=epoch, loss=total / steps, held_mean_ap=ap))
        print(f"  {arm} seed {seed} epoch {epoch} loss {total / steps:.4f} held mAP {ap:.4f}", flush=True)
        if ap > best_ap + 1e-4:
            best_ap, bad, best_aps = ap, 0, aps
            best = {k_: v.detach().clone() for k_, v in model.state_dict().items()}
            best_epoch = epoch
        else:
            bad += 1
            if bad >= patience:
                break
    state = dict(state=best, mean=mean, std=std, d=x.shape[1], k=k)
    return state, dict(best_epoch=best_epoch, held_mean_ap=best_ap, held_ap=best_aps, epochs_run=len(history),
                       seconds=round(time.time() - t0, 1), history=history,
                       positive_weight={k_: float(v) for k_, v in zip(KEYS, pw.cpu().numpy())})


def model_file(arm: str, seed: int) -> Path:
    return WORK / "models" / f"{arm}_seed{seed}.pt"


def run_train(arms: list[str]) -> None:
    import torch
    from rsed.memguard import start_memory_guard
    start_memory_guard(7000)
    log_path = WORK / "train_log.json"
    log = json.loads(log_path.read_text()) if log_path.exists() else {}
    for tagger in TAGGERS:
        for group in (ARMS, SEQ_ARMS):
            todo = [a for a in arms if a in group and group[a][0] == tagger
                    and not all(model_file(a, s).exists() for s in SEEDS)]
            if todo:
                train_group(tagger, todo, group is SEQ_ARMS, log, log_path)


def train_group(tagger: str, todo: list[str], on_sequences: bool, log: dict, log_path: Path) -> None:
    import torch
    if on_sequences:
        import sequences
        x, y, m, held, ctx, report = sequences.training_data(tagger)
        log.setdefault("data_sequences", {})[tagger] = report
    else:
        x, y, m, held, ctx, report = training_data(tagger)
        log.setdefault("data", {})[tagger] = report
    for arm in todo:
        log.setdefault(arm, {})
        for seed in SEEDS:
            if model_file(arm, seed).exists():
                continue
            state, rep = train_arm(arm, seed, x, y, m, held, ctx)
            model_file(arm, seed).parent.mkdir(parents=True, exist_ok=True)
            torch.save(state, model_file(arm, seed))
            log[arm][str(seed)] = rep
            save_json(log_path, log)
            torch.cuda.empty_cache()
    del x, y, m, held, ctx


STREAM_PARTS = ("hosp_cal", "hosp_val", "test_bg", "home_cal", "home_bg")


def _successor(prev: str, cur: str) -> bool:
    """Whether background clip `cur` continues `prev` in time: the next segment of the same CochlScene recording, or
    the next SINS minute."""
    if prev.startswith("cochl/"):
        (a, i), (b, j) = (k.rsplit("/", 1)[1].rsplit("_", 1) for k in (prev, cur))
        return a == b and int(j) == int(i) + 1
    from datetime import datetime
    t0, t1 = (datetime.strptime(k.split("/", 1)[1], "%Y%m%d_%H%M%S") for k in (prev, cur))
    return 55 <= (t1 - t0).total_seconds() <= 65


def continuity_rows(hw) -> np.ndarray:
    """Per window, the stretch of continuous audio it belongs to: consecutive clips of one recording are joined, so
    an arm trained on long sequences keeps its history across clip boundaries (episodes are still counted per clip)."""
    link = np.r_[False, [_successor(a.bg_key, b.bg_key) for a, b in zip(hw.rows[:-1], hw.rows[1:])]]
    return np.cumsum(~link)[hw.row]

# ---------------------------------------------------------------------------------------------- scoring
SCORED_PARTS = tuple(PARTS) + ("real", "real_reset10")
# real_reset10 (diagnostic): the real recordings with the history cut every 10 s, so each window sees at most the
# windows of its own 10 s block, as in the 10 s training mixtures and the 10 s CochlScene calibration clips


def score_file(arm: str, name: str) -> Path:
    return WORK / "scores" / arm / f"{name}.npz"


def load_model(arm: str, seed: int):
    import torch
    s = torch.load(model_file(arm, seed), weights_only=False)
    model = make_head(s["d"]).cuda()
    model.load_state_dict(s["state"])
    return model.eval(), s


def run_score(arms: list[str]) -> None:
    for tagger in TAGGERS:
        mine = [a for a in arms if ALL_ARMS[a][0] == tagger]
        if not mine:
            continue
        models = {a: [load_model(a, s) for s in SEEDS] for a in mine}
        for name in SCORED_PARTS:
            if all(score_file(a, name).exists() for a in mine):
                continue
            hw, x = part_inputs(tagger, "real" if name == "real_reset10" else name)
            if name in ("real", "real_reset10"):
                from rsed.recordings import RecordingStore
                store = RecordingStore.named()
                z = np.load(tagger_file(tagger, "real"))
                index = json.loads(str(z["index"]))
                row = np.zeros(len(x), np.int64)
                for i, slug in enumerate(sorted(index)):
                    a, b = index[slug]
                    block = np.floor(np.asarray(store.window_starts(slug, 2, 1)) / 10).astype(np.int64)
                    row[a:b] = i * 100000 + (block if name == "real_reset10" else 0)
            else:
                row = hw.row
                assert np.all(np.diff(row) >= 0) and all(np.all(np.diff(hw.start_s[row == r]) > 0)
                                                          for r in np.unique(row)[:50])
            ctx = context_index(row, CONTEXT)
            ctx_seq = context_index(continuity_rows(hw), CONTEXT) if name in STREAM_PARTS else ctx
            for arm in mine:
                z = []
                for model, s in models[arm]:
                    c = ctx_seq if arm in SEQ_ARMS else ctx
                    z.append(run_model(model, Batches(x, c, s["mean"], s["std"], s["k"]), len(x)))
                path = score_file(arm, name)
                path.parent.mkdir(parents=True, exist_ok=True)
                np.savez(path, logits=np.stack(z).astype(np.float32), row=row)
            print(f"scored {name} ({len(x)} windows) for {', '.join(mine)}", flush=True)


# ---------------------------------------------------------------------------------------------- Strix 3.6
STRIX_PARTS = {"hosp_cal": data.TRAIN_STREAM, "hosp_val": data.VAL_STREAM,
               "test_bg": zs.COCHL_TEST_STREAM, "test_mix": zs.COCHL_TEST_MIX,
               "home_cal": data.SINS_PARTS["home_cal"], "home_bg": data.SINS_PARTS["home_bg"],
               "home_mix": data.SINS_PARTS["home_mix"], "home_cry": "sins_test"}
STRIX_COLUMNS = ("explosion:explosion", "explosion:fireworks") + tuple(k for k in KEYS if k != "explosion")


def strix_features(detector, main: np.ndarray, extra_wide: np.ndarray, row: np.ndarray | None):
    """Strix 3.6's feature vectors from the wide graph's INT8 outputs: the same blocks and direct logits, the four
    crying-like outputs, and of the wide graph's additional logits the six Strix 3.6 keeps (same quantisation)."""
    wide = json.loads((STRIX_CACHE / "features.json").read_text())["additional_audioset_classes"]
    mine = json.loads((detector.bundle / detector.spec.feature_metadata).read_text())["additional_audioset_classes"]
    extra = np.hstack([extra_wide[:, :4], extra_wide[:, [4 + wide.index(c) for c in mine]]])
    return detector.features(main, extra, row)


def strix_raw(detector, features) -> np.ndarray:
    """(W, 9) Strix 3.6's raw score sources: explosion's two AudioSet parts, then each other hazard's head logit."""
    from rsed.detector.sources import ScoringContext
    ctx = ScoringContext(features, detector.heads)
    cols = []
    for h in detector.spec.hazards:
        r = h.source.raw(ctx)
        assert r.shape[1] == (2 if h.key == "explosion" else 1), h.key
        cols.append(r)
    return np.hstack(cols).astype(np.float32)


def run_strix() -> dict:
    from rsed.detector import Detector, bundle_path
    from rsed.recordings import RecordingStore
    det = Detector.load(bundle_path(STRIX))
    assert [h.key for h in det.spec.hazards] == list(KEYS)
    report = {}
    for name, part in STRIX_PARTS.items():
        hw, _ = full_windows(name)
        keep = selected_rows(name, hw)
        want = np.flatnonzero(keep[hw.row])
        with np.load(STRIX_CACHE / "cache" / f"feat_{part}.npz") as z:
            have = z["windows"]
            pos = np.searchsorted(have, want)
            assert np.array_equal(have[np.minimum(pos, len(have) - 1)], want), f"{name}: windows without Strix features"
            main, extra = z["strix"][pos], z["cry4"][pos]
        sel = hw.select_rows(keep)
        raw = strix_raw(det, strix_features(det, main, extra, sel.row))
        path = score_file(STRIX, name)
        path.parent.mkdir(parents=True, exist_ok=True)
        np.savez(path, raw=raw, row=sel.row)
        report[name] = dict(windows=len(want))
    store = RecordingStore.named()
    slugs = [s for s in store.slugs() if store.labels_of(s) is not None]
    raws, index, n, worst = [], {}, 0, 0.0
    for slug in sorted(slugs):
        with np.load(STRIX_CACHE / "real" / f"{slug}.npz") as z:
            f = strix_features(det, z["main"], z["extra"], None)
        raws.append(strix_raw(det, f))
        stored = np.asarray(json.loads(store.model_file(slug, STRIX).read_text())["scores_by_set"]["hospital"])
        worst = max(worst, float(np.abs(det.scores(f, "hospital") - stored).max()))
        index[slug] = [n, n + len(f)]
        n += len(f)
    np.savez(score_file(STRIX, "real"), raw=np.concatenate(raws), index=json.dumps(index))
    report["real"] = dict(windows=n, max_abs_score_difference_to_stored_runs=worst)
    assert worst < 1e-5, f"Strix 3.6 scores differ from its stored real-life runs by {worst}"
    save_json(WORK / "strix_log.json", report)
    print(report, flush=True)
    return report


def main():
    p = argparse.ArgumentParser()
    p.add_argument("phase", choices=("plan", "extract", "real", "train", "score", "strix", "linear", "seqplan",
                                     "seqextract", "analyse"))
    p.add_argument("--parts", nargs="+", default=list(PARTS), choices=list(PARTS))
    p.add_argument("--arms", nargs="+", default=list(ARMS), choices=list(ALL_ARMS))
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--limit", type=int, default=None, help="smoke test: only the first n selected rows, nothing saved")
    args = p.parse_args()
    if args.phase == "plan":
        plan()
    elif args.phase == "extract":
        run_extract(args.parts, args.workers, args.limit)
    elif args.phase == "real":
        log_path = WORK / "extract_log.json"
        log = json.loads(log_path.read_text()) if log_path.exists() else {}
        log["real"] = extract_real(load_embedders())
        print(log["real"], flush=True)
        save_json(log_path, log)
    elif args.phase == "train":
        run_train(args.arms)
    elif args.phase == "score":
        run_score(args.arms)
    elif args.phase == "strix":
        run_strix()
    elif args.phase in ("seqplan", "seqextract"):
        sys.path.insert(0, str(HERE))
        import sequences
        sequences.plan() if args.phase == "seqplan" else sequences.run_extract(args.workers, args.limit)
    elif args.phase == "linear":
        sys.path.insert(0, str(HERE))
        from linear import run
        run()
    else:
        sys.path.insert(0, str(HERE))
        from context_analyse import analyse
        analyse()


if __name__ == "__main__":
    main()
