"""Realistic training sequences for the context retry: long continuous backgrounds with several hazards and
distractor sounds, so that full history is the normal case and "something changed" does not mean "hazard".

Why: trained on 10 s single-event mixtures, the 10 s teachers lost 15-17 points to the 2 s ones on the real
recordings. Each 10 s mixture pastes one event on a steady scene, which a model with history can solve by noticing
change; real audio changes all the time.

A sequence (SEQUENCE_SECONDS long):
  background   CochlScene Train: consecutive segments of one recording (Bus_user0005_14867590_000, _001, ...);
               or SINS tune, a stretch of one minute file of the days after the first 24 h (those are the home
               calibration). No clip of the five hospital-like calibration draws, no clip a listener heard a hazard
               in, never CochlScene Val / Test or SINS test days.
  hazards      0-3 events from the development hazard events (CochlScene Train mixtures' events in scope, adult and
               baby crying), each used as often as the 10 s training mixtures use it (3 renders of a hazard mixture
               event, 20 of a crying clip), so every class keeps its share of the old training data
  distractors  0-3 FSD50K dev clips of everyday sounds (speech, music, laughter, doors, dishes, traffic...), no clip
               with a hazard-like label and no clip used as a hazard event
Hazards and distractors are added the same way (prepare_event trimming, the hazards' EBR levels 0-30 dB against the
10 s of background around the event, uniform onsets, overlaps allowed); impulsive sounds keep at most 4 s,
continuous ones up to 20 s. Where the sum exceeds 0.99 a causal limiter turns the whole mixture down (no look-ahead:
10 ms blocks, 0.5 s hold, 20 dB/s release), as broadcast audio is limited: the EBR stays exact, and a later event
never changes earlier windows (scaling the whole sequence, as the 10 s mixtures do, would). Many CochlScene clips peak
near full scale, so lowering only the event's own gain would leave labelled events inaudible.
Hold-out: held backgrounds (CochlScene user, SINS file), held event clips and held distractor clips (rsed.build.
splits.held) only meet in held sequences, which stop training. SINS sequences are band-limited like every SINS part.
"""
from __future__ import annotations

import csv
import json
import time
from pathlib import Path

import numpy as np

import teacher as T
from rsed.build import data
from rsed.build.splits import held, user_of
from rsed.hazards.mixtures import EVENT_ROOTS, SR

SEQUENCE_SECONDS = 40.0
COUNTS, COUNT_P = (0, 1, 2, 3), (0.15, 0.35, 0.30, 0.20)  # hazards per sequence, and distractors per sequence
SINS_SHARE = 0.2
EBRS = (0.0, 6.0, 10.0, 20.0, 30.0)
CAP_IMPULSIVE, CAP_CONTINUOUS = 4.0, 20.0
SEQ_PARTS = {"seq_cochl": "full", "seq_sins": "8k"}
BLOCKED = ("Explosion", "Boom", "Gunshot", "Fireworks", "Glass", "Shatter", "Chink", "Crack", "Scream", "Shout",
           "Yell", "Crying", "Alarm", "Siren", "Bell", "Chime", "Ringtone", "Telephone", "Buzz", "horn", "Bark",
           "Dog", "Growl", "Fire", "Thunder", "Screech")
IMPULSIVE_LABELS = {"Door", "Slam", "Knock", "Thump_and_thud", "Hammer", "Clapping", "Finger_snapping",
                    "Coin_(dropping)", "Cupboard_open_or_close", "Drawer_open_or_close", "Keys_jangling", "Tick",
                    "Cough", "Sneeze", "Dishes_and_pots_and_pans", "Cutlery_and_silverware", "Crushing", "Tearing",
                    "Zipper_(clothing)", "Camera", "Squeak", "Drip", "Sliding_door", "Scissors", "Writing", "Burping_and_eructation"}
FSD50K_DEV = Path("data/fsd50k/FSD50K.ground_truth/dev.csv")


# ---------------------------------------------------------------------------------------------- pools
def hazard_events() -> list[dict]:
    """The development hazard events (unique by clip and segment) with their hazard, kind and hold-out."""
    from rsed.hazards.classes import by_key, canonical_key
    kinds = {k: h.kind for k, h in by_key().items()}
    review = data.reviewed_crying_clips()
    rows = [r for r in data.manifest(data.TRAIN_MIX).rows if r.hazard and T.hazard_of(r) in T.KEYS]
    for part in ("train", "baby_train"):
        rows += [T.MixRow(**r) for r in json.loads((data.CRYING / f"{part}_rows.json").read_text())]
    out, repeats = {}, {}
    for r in rows:
        key = (r.event_source, r.event_ref, r.event_start, r.event_end)
        repeats[key] = repeats.get(key, 0) + 1
        out.setdefault(key, dict(kind_of="hazard", hazard=T.hazard_of(r), source=r.event_source, ref=r.event_ref,
                                 start=r.event_start, end=r.event_end, clip=r.event_clip,
                                 cap=CAP_IMPULSIVE if kinds[canonical_key(r.hazard)] == "impulsive" else CAP_CONTINUOUS,
                                 mask_adult_cry=r.event_clip in review and T.hazard_of(r) != "adult_cry",
                                 held=held(r.event_clip)))
    for key, e in out.items():
        e["repeats"] = repeats[key]
    return sorted(out.values(), key=lambda e: (e["hazard"], e["clip"], str(e["start"])))


def hazard_clips() -> set[str]:
    """Every FSD50K clip any hazard part uses (in scope or not), which a distractor must not be."""
    clips = {r.event_clip for r in data.manifest(data.TRAIN_MIX).rows if r.hazard}
    for part in ("train", "baby_train", "cochl_test", "sins_test"):
        clips |= {r["event_clip"] for r in json.loads((data.CRYING / f"{part}_rows.json").read_text())}
    return clips | data.reviewed_crying_clips()


def distractors() -> list[dict]:
    blocked = hazard_clips()
    out = []
    with open(FSD50K_DEV) as f:
        for r in csv.DictReader(f):
            labels = r["labels"].split(",")
            clip = f"dev/{r['fname']}"
            if clip in blocked or any(b.lower() in lab.lower() for lab in labels for b in BLOCKED):
                continue
            out.append(dict(kind_of="distractor", hazard="", source="fsd50k", ref=f"FSD50K.dev_audio/{r['fname']}.wav",
                            start=None, end=None, clip=clip, labels=labels,
                            cap=CAP_IMPULSIVE if IMPULSIVE_LABELS & set(labels) else CAP_CONTINUOUS,
                            mask_adult_cry=False, held=held(clip)))
    return out


def cochl_runs(n_segments: int) -> list[dict]:
    """Runs of n consecutive CochlScene Train segments of one recording (no calibration or heard-hazard clip)."""
    calibration = set().union(*T.draw_keys())
    heard = data.background_hazard_clips(data.BACKGROUND_REVIEW)
    by_rec: dict[str, list] = {}
    for r in data.manifest(data.TRAIN_STREAM).rows:
        stem = r.bg_key.rsplit("/", 1)[1]
        rec, seg = stem.rsplit("_", 1)
        by_rec.setdefault(rec, []).append((int(seg), r))
    runs = []
    for rec, segs in sorted(by_rec.items()):
        segs.sort(key=lambda s: s[0])
        cur = []
        for seg, r in segs:
            ok = r.bg_key not in calibration and r.bg_key not in heard
            if ok and cur and seg == cur[-1][0] + 1:
                cur.append((seg, r))
            else:
                cur = [(seg, r)] if ok else []
            if len(cur) == n_segments:
                runs.append(dict(kind="cochl", paths=[x.bg_path for _, x in cur], keys=[x.bg_key for _, x in cur],
                                 scene=r.scene, held=held(user_of(r))))
                cur = []
    return runs


def sins_files() -> list[dict]:
    from rsed.hazards.mixtures import sins_backgrounds
    first = {r.bg_key for r in data.manifest(data.SINS_PARTS["home_cal"]).rows}
    return [dict(kind="sins", paths=[b.path], keys=[b.key], scene="home", held=held(b.key))
            for b in sins_backgrounds("data/sins", "tune", 1) if b.key not in first]


def build_sequences() -> list[dict]:
    """Every sequence of both pools, deterministic."""
    rng = np.random.default_rng(20261211)
    events, extra = hazard_events(), distractors()
    runs = cochl_runs(int(SEQUENCE_SECONDS // 10))
    sins = sins_files()
    out = []
    for is_held in (False, True):
        pool = [e for e in events if e["held"] == is_held for _ in range(e["repeats"])]
        order = rng.permutation(len(pool))
        dpool = [d for d in extra if d["held"] == is_held]
        bgs = {"cochl": [b for b in runs if b["held"] == is_held], "sins": [b for b in sins if b["held"] == is_held]}
        used = {"cochl": rng.permutation(len(bgs["cochl"])).tolist(), "sins": rng.permutation(len(bgs["sins"])).tolist()}
        i = 0
        while i < len(order):
            n = int(rng.choice(COUNTS, p=COUNT_P))
            chosen = [pool[j] for j in order[i:i + n]]
            i += n
            kind = "sins" if rng.random() < SINS_SHARE else "cochl"
            if not used[kind]:
                used[kind] = rng.permutation(len(bgs[kind])).tolist()  # reuse backgrounds once all were used
            bg = bgs[kind][used[kind].pop()]
            items = chosen + [dpool[int(j)] for j in rng.integers(len(dpool), size=int(rng.choice(COUNTS, p=COUNT_P)))]
            placed = [dict(e, ebr=float(rng.choice(EBRS)), onset_u=float(rng.random())) for e in items]
            out.append(dict(id=f"{'held' if is_held else 'train'}/{len(out)}", held=is_held, part=f"seq_{kind}",
                            background=dict(bg, offset=float(rng.uniform(0, 60 - SEQUENCE_SECONDS)) if kind == "sins"
                                            else 0.0), events=placed))
    return out


def sequences(part: str) -> list[dict]:
    path = T.WORK / "sequences.json"
    if not path.exists():
        T.save_json(path, build_sequences())
    return [s for s in json.loads(path.read_text()) if s["part"] == part]


# ---------------------------------------------------------------------------------------------- rendering
def limit(y: np.ndarray, block: float = 0.01, hold: float = 0.5, release_db_per_s: float = 20.0) -> np.ndarray:
    """Per-sample gain of a causal peak limiter keeping |y| <= 0.99: per 10 ms block the gain the block needs, held
    over the past 0.5 s, recovering at most 20 dB/s; it never anticipates a later peak."""
    from numpy.lib.stride_tricks import sliding_window_view
    b = int(block * SR)
    peaks = np.abs(np.pad(y, (0, (-len(y)) % b))).reshape(-1, b).max(1)
    need = np.minimum(1.0, 0.99 / np.maximum(peaks, 1e-9))
    h = int(round(hold / block))
    held_need = sliding_window_view(np.r_[np.ones(h - 1), need], h).min(1)
    step = 10 ** (release_db_per_s * block / 20)
    env, g = np.empty_like(held_need), 1.0
    for i, v in enumerate(held_need):
        g = min(v, g * step, 1.0)
        env[i] = g
    return np.repeat(env, b)[:len(y)].astype(np.float32)


def render_sequence(seq: dict, events) -> tuple[np.ndarray, list[dict]]:
    from rsed.hazards.mixtures import _read_background, background_loudness, event_loudness, load_segment, prepare_event
    n = int(SEQUENCE_SECONDS * SR)
    bg = seq["background"]
    if bg["kind"] == "cochl":
        parts = []
        for p in bg["paths"]:
            y = _read_background(p)[:10 * SR]
            y = y - y.mean()
            parts.append(np.pad(y, (0, 10 * SR - len(y))))
        base = np.concatenate(parts)
    else:
        base = load_segment(bg["paths"][0], bg["offset"], SEQUENCE_SECONDS)[:n]
        base = base - base.mean()
        base = np.pad(base, (0, n - len(base)))
    base = base.astype(np.float32)
    mix = base.copy()
    placed = []
    for e in seq["events"]:
        ev = prepare_event(events.load(e["source"], e["ref"]), e["start"], e["end"], e["cap"])[:n - SR]
        ev = ev - ev.mean()
        o = int(0.5 * SR + e["onset_u"] * max(n - len(ev) - SR, 0))
        c = o + len(ev) // 2
        local = base[max(0, c - 5 * SR):max(0, c - 5 * SR) + 10 * SR]
        gain = 10 ** ((e["ebr"] - (event_loudness(ev) - background_loudness(local))) / 20)
        mix[o:o + len(ev)] += gain * ev
        placed.append(dict(kind_of=e["kind_of"], hazard=e["hazard"], clip=e["clip"], onset=o / SR,
                           offset=(o + len(ev)) / SR, ebr=e["ebr"], mask_adult_cry=e["mask_adult_cry"]))
    env = limit(mix)
    for e in placed:
        a, b = int(e["onset"] * SR), int(e["offset"] * SR)
        e["limiter_db"] = float(20 * np.log10(max(float(env[a:b].min()), 1e-12)))
    return np.ascontiguousarray(np.clip(mix * env, -0.99, 0.99), dtype=np.float32), placed


class _SequenceDataset:
    def __init__(self, seqs: list[dict], eight_k: bool):
        self.seqs, self.eight_k, self.events = seqs, eight_k, None

    def __len__(self):
        return len(self.seqs)

    def __getitem__(self, i):
        import torch
        from rsed.hazards.mixtures import EventAudio, band_limit
        if self.events is None:
            self.events = EventAudio(EVENT_ROOTS)
        try:
            y, placed = render_sequence(self.seqs[i], self.events)
            err = ""
        except Exception as e:  # noqa: BLE001  reported, fatal after the run
            y, placed, err = np.zeros(int(SEQUENCE_SECONDS * SR), np.float32), [], repr(e)
        if self.eight_k:
            y = band_limit(y)
        return i, torch.from_numpy(y), placed, err


def _collate(batch):
    return batch


def extract_sequences(part: str, embedders: list, workers: int, limit: int | None = None) -> dict:
    import torch
    from torch.utils.data import DataLoader
    from rsed.audio import tile_starts
    from rsed.hazards.mixtures import _cut_windows
    from tqdm import tqdm
    seqs = sequences(part)[:limit]
    ds = _SequenceDataset(seqs, SEQ_PARTS[part] == "8k")
    loader = DataLoader(ds, batch_size=4, shuffle=False, num_workers=workers, collate_fn=_collate)
    got = {e.name: {"logits": [], "embedding": []} for e in embedders}
    rows, starts, events, errors = [], [], [None] * len(seqs), {}
    win, hop = 2 * SR, SR
    t0 = time.time()
    with torch.inference_mode():
        for batch in tqdm(loader, desc=f"sequences {part}", unit="batch"):
            xs = []
            for i, y, placed, err in batch:
                if err:
                    errors[seqs[i]["id"]] = err
                events[i] = placed
                st = tile_starts(len(y), win, hop)
                xs.append(_cut_windows(y.cuda(), win, hop, len(st)))
                rows += [i] * len(st)
                starts += [s / SR for s in st]
            x = torch.cat(xs)
            for e in embedders:
                outs = [e.features(x[k:k + 256]) for k in range(0, len(x), 256)]
                for key, name in (("logits", "logits"), ("blocks", "embedding")):
                    got[e.name][name].append(torch.cat([o[key] for o in outs]).float().cpu().numpy().astype(np.float16))
    if errors:
        raise RuntimeError(f"{part}: {len(errors)} sequences failed: {list(errors.items())[:3]}")
    meta = dict(part=part, sequences=len(seqs), sequence_seconds=SEQUENCE_SECONDS, bandwidth=SEQ_PARTS[part])
    for e in embedders:
        if limit is None:
            path = T.tagger_file(e.name, part)
            path.parent.mkdir(parents=True, exist_ok=True)
            np.savez(path, logits=np.concatenate(got[e.name]["logits"]),
                     embedding=np.concatenate(got[e.name]["embedding"]), row=np.asarray(rows, np.int32),
                     start_s=np.asarray(starts, np.float32), sequences=json.dumps(seqs), events=json.dumps(events),
                     meta=json.dumps(meta))
    return dict(sequences=len(seqs), windows=len(rows), seconds=round(time.time() - t0, 1), events=events)


# ---------------------------------------------------------------------------------------------- labels
def labels(seqs: list[dict], events: list[list[dict]], row: np.ndarray, start_s: np.ndarray):
    """(y (W, 8), mask (W, 8), held (W,)): positive where a window overlaps an event of the hazard by >= 0.2 s; an
    output is left out where its hazard's events only touch the window by less; adult crying is left out around
    events of a clip reviewed as adult crying."""
    y = np.zeros((len(row), len(T.KEYS)), np.uint8)
    amb = np.zeros(y.shape, bool)
    for i, evs in enumerate(events):
        w = np.flatnonzero(row == i)
        for e in evs:
            ov = np.minimum(start_s[w] + 2.0, e["offset"]) - np.maximum(start_s[w], e["onset"])
            if e["kind_of"] == "hazard":
                j = T.KEYS.index(e["hazard"])
                y[w[ov >= T.LABEL_OVERLAP_S], j] = 1
                amb[w[(ov > 0) & (ov < T.LABEL_OVERLAP_S)], j] = True
            if e["mask_adult_cry"]:
                amb[w[ov > 0], T.KEYS.index("adult_cry")] = True
    mask = ~(amb & (y == 0))
    return y, mask, np.array([s["held"] for s in seqs])[row]


def load(tagger: str, part: str) -> dict:
    with np.load(T.tagger_file(tagger, part)) as z:
        d = {k: z[k] for k in ("logits", "embedding", "row", "start_s")}
        d["sequences"], d["events"] = json.loads(str(z["sequences"])), json.loads(str(z["events"]))
    return d


def report(events_by_part: dict) -> dict:
    """Counts of the rendered sequences: events per hazard, achieved EBR shortfalls."""
    out = {}
    for part, events in events_by_part.items():
        flat = [e for evs in events for e in evs]
        duck = [-e["limiter_db"] for e in flat]
        out[part] = dict(sequences=len(events),
                         hazards={k: sum(e["hazard"] == k for e in flat) for k in T.KEYS},
                         distractors=sum(e["kind_of"] == "distractor" for e in flat),
                         limited=int(sum(d > 0.01 for d in duck)),
                         limited_by_more_than_6db=int(sum(d > 6 for d in duck)),
                         limiter_db_median_when_limited=float(np.median([d for d in duck if d > 0.01] or [0.0])))
    return out


def run_extract(workers: int, limit: int | None) -> None:
    from rsed.memguard import start_memory_guard
    start_memory_guard(6500)
    embedders = T.load_embedders()
    log_path = T.WORK / "sequence_log.json"
    log = json.loads(log_path.read_text()) if log_path.exists() and limit is None else {}
    for part in SEQ_PARTS:
        if limit is None and all(T.tagger_file(t, part).exists() for t in T.TAGGERS):
            print(f"cached: {part}", flush=True)
            continue
        rep = extract_sequences(part, embedders, workers, limit)
        events = rep.pop("events")
        rep.update(report({part: events})[part])
        print(part, rep, flush=True)
        if limit is None:
            log[part] = rep
            T.save_json(log_path, log)
        else:
            seqs = sequences(part)[:limit]
            row = np.repeat(np.arange(len(seqs)), int(SEQUENCE_SECONDS) - 1)
            start = np.tile(np.arange(int(SEQUENCE_SECONDS) - 1, dtype=np.float32), len(seqs))
            y, m, h = labels(seqs, events, row, start)
            full = (np.arange(len(row)) % (int(SEQUENCE_SECONDS) - 1)) >= T.CONTEXT - 1
            print("smoke: positive windows", dict(zip(T.KEYS, y.sum(0).tolist())), "masked", int((~m).sum()),
                  "full history share", round(float(full.mean()), 3), "held", int(h.sum()), flush=True)
            for s, evs in list(zip(seqs, events))[:3]:
                print(" ", s["id"], s["background"]["keys"][:1], [(e["kind_of"][0], e["hazard"], round(e["onset"], 1),
                                                                    round(e["offset"], 1), e["ebr"],
                                                                    round(e["limiter_db"], 1)) for e in evs])


def plan() -> None:
    seqs = json.loads((T.WORK / "sequences.json").read_text()) if (T.WORK / "sequences.json").exists() else None
    if seqs is None:
        seqs = build_sequences()
        T.save_json(T.WORK / "sequences.json", seqs)
    from collections import Counter
    for part in SEQ_PARTS:
        mine = [s for s in seqs if s["part"] == part]
        c = Counter(e["hazard"] or "distractor" for s in mine for e in s["events"])
        print(part, "sequences", len(mine), "held", sum(s["held"] for s in mine), "windows",
              len(mine) * (int(SEQUENCE_SECONDS) - 1), dict(c), flush=True)
    print("distractor pool", len(distractors()), "cochl runs", len(cochl_runs(int(SEQUENCE_SECONDS // 10))),
          "sins files", len(sins_files()))


# ---------------------------------------------------------------------------------------------- training data
def inputs(tagger: str, d: dict) -> np.ndarray:
    """As teacher.part_inputs: dymn20 its embedding, mn04 [blocks | Strix 3.6's 29 logits]."""
    x = d["embedding"] if tagger == "dymn20" else np.hstack([d["embedding"], d["logits"][:, T.strix_logit_columns()]])
    return np.ascontiguousarray(x, dtype=np.float16)


def training_data(tagger: str):
    """The sequences of both kinds and the background clips (teacher.py's train_bg): x, y, mask, held, context."""
    xs, ys, ms, hs, cs, base, rep = [], [], [], [], [], 0, {}
    for part in SEQ_PARTS:
        d = load(tagger, part)
        y, m, h = labels(d["sequences"], d["events"], d["row"], d["start_s"])
        xs.append(inputs(tagger, d))
        c = T.context_index(d["row"], T.CONTEXT)
        cs.append(np.where(c >= 0, c + base, -1))
        ys.append(y), ms.append(m), hs.append(h)
        rep[part] = dict(windows=len(y), held=int(h.sum()), positives={k: int((y[:, j] & m[:, j]).sum())
                                                                       for j, k in enumerate(T.KEYS)})
        base += len(y)
    hw, x = T.part_inputs(tagger, "train_bg")
    y, m, h = T.labels("train_bg", hw)
    c = T.context_index(hw.row, T.CONTEXT)
    xs.append(x), ys.append(y), ms.append(m), hs.append(h), cs.append(np.where(c >= 0, c + base, -1))
    rep["train_bg"] = dict(windows=len(y), held=int(h.sum()))
    return np.concatenate(xs), np.concatenate(ys), np.concatenate(ms), np.concatenate(hs), np.concatenate(cs), rep
