"""Listening examples of the 2026-11-30 mentor report: pick, render, and run them on the ESP32-S3.

    PYTHONPATH=src .venv/bin/python scripts/report_2026_11_30_examples.py select
    PYTHONPATH=src:<dir with pyserial> .venv-export/bin/python scripts/report_2026_11_30_examples.py board --group home
        (board flashed with the detect app, RSED_DETECTOR=strix_2)
    PYTHONPATH=src:<dir with pyserial> .venv-export/bin/python scripts/report_2026_11_30_examples.py board --group hospital
        (board flashed with RSED_DETECTOR=strix_2_hospital_d2)

Model: Strix 2 (int8). Home = SINS test set with the frozen SINS thresholds; hospital-like = CochlScene Test
hospital-like scenes (allowed by the user for reporting the frozen models) with the thresholds of calibration
draw 2 (the median false-alarm draw, 24 h of hospital-like CochlScene Train).

`select` picks the examples by a fixed rule (seed 20261130) from the decisions of the stored int8 features:
  home: one loud (+20/+30 dB) clearly detected event per hazard (its score is above the threshold in at least
        k + 1 windows overlapping the event, one more than its k-of-n rule needs, so it is not a borderline case); one mid-level (+6/+10/+12 dB) event of glass break,
        scream and dog bark, whatever the outcome; two loud missed events; three of the false-alarm episodes on the
        13.58 h home background; one background clip with no alert
  hospital: one loud clearly detected event of glass break, scream, alarm, siren and dog bark; two false-alarm episodes;
        one background clip with no alert
then renders each clip as the benchmark did (int16), writes its MP3 (peak-normalised for listening only) and the
image of its log-mel spectrogram, and stores the PC decisions. `board` streams the same int16 audio through the
detect firmware and stores the board's own per-window scores and decisions, which the report shows.
Output: research/model_timeline/web-reports/2026-11-30/{audio,images,examples.json}.
"""
from __future__ import annotations

import argparse
import json
import struct
import sys
import time
import zlib
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "rsed_c/host"))
OUT = ROOT / "research/model_timeline/web-reports/2026-11-30"
FROZEN = ROOT / "src/rsed/metadata/hazard_models/gen2_int8_site24h.json"
HOSPITAL = ROOT / "research/benchmark_results/labelled_hazards/gen2_hospital_cochlscene.json"
HOSPITAL_DRAW = 2
SR, WIN, HOP = 32000, 64000, 32000
LOUD, MID = (20.0, 30.0), (6.0, 10.0, 12.0)
ORDER = ["explosion", "glass_break", "scream", "alarm", "baby_cry", "siren", "fireworks", "dog_bark"]
ROOTS = {"fsd50k": "data/fsd50k", "esc50": "data/ESC-50-master", "aob": "data/aob"}
SEED = 20261130
EXCERPT = 14.0  # seconds shown of a long background clip


# ------------------------------------------------------------------------------------ decisions (Python)
def load_windows(part: str, feat_file: str, keep_scenes=None):
    """Cache windows of `part` with logits = [direct AudioSet logits, head outputs] of Strix 2 int8."""
    import hazard_heads_int8_experiment as E
    from cochl_report import keep_scenes as keep
    from rsed.hazard_head import LinearHead
    from rsed.hazard_mix import HazardWindows
    spec = json.loads(FROZEN.read_text())["models"]["Strix 2"]
    head = LinearHead.load(FROZEN.parent / spec["head_file"])
    hw = HazardWindows.load(ROOT / f"cache/v6/hazards_mn04_{part}.npz")
    hw = keep(hw, keep_scenes) if keep_scenes else hw
    m = E.meta("strix")
    _, scale, zp = E.columns(m)
    with np.load(E.FEAT / feat_file) as z:
        raw = z["strix"].astype(np.float32)
    x = (raw - zp) * scale
    assert len(x) == len(hw.row), (part, len(x), len(hw.row))
    d = sum(m["block_dims"])
    z = head.logits(x)
    return replace(hw, logits=np.column_stack([x[:, d:], z]).astype(np.float32), extra={})


def strix_rules(thresholds=None):
    spec = json.loads(FROZEN.read_text())["models"]["Strix 2"]
    tags, keys = spec["direct_audioset_classes"], spec["head_keys"]
    rules, cols = {}, {}
    for k, h in spec["hazards"].items():
        t, u = (thresholds or {}).get(k, (h["primary_threshold"], h["fallback_threshold"]))
        rules[k] = {"rule": h["rule"], "primary_threshold": t, "fallback_threshold": u}
        cols[k] = ([len(tags) + keys.index(k)] if h["source"] == "head"
                   else [tags.index(int(c.split(":")[1])) for c in h["column"]])
    return rules, cols


def decide(mix, bg, rules, cols):
    """strix_int8_board_benchmark.evaluate() with arrays: detected per mixture row, fired per background window."""
    from rsed.hazard_eval import event_hits, kofn
    from rsed.hazards import canonical_key
    from strix_fallback import fallback_score
    keys = np.array([canonical_key(r.hazard) if r.hazard else "" for r in mix.rows])
    detected = np.zeros(len(mix.rows), bool)
    fired = np.zeros((len(rules), len(bg.row)), bool)
    for i, (k, d) in enumerate(rules.items()):
        rule = tuple(d["rule"])
        t, u = d["primary_threshold"], d["fallback_threshold"]
        b, x = bg.probs(cols[k]), mix.probs(cols[k])
        q = kofn(b >= t, bg.row, rule)
        fired[i] = q | (fallback_score(b, bg.row, q) >= u)
        r = kofn(x >= t, mix.row, rule)
        primary, _ = event_hits(x, t, mix, rule)
        extended = replace(mix, offset=mix.offset + (rule[1] - 1) * mix.meta["hop_seconds"])
        fallback, _ = event_hits(fallback_score(x, mix.row, r), u, extended)
        own = keys == k
        detected[own] = (primary | fallback)[own]
    return keys, detected, fired


# ------------------------------------------------------------------------------------------- selection
def select() -> None:
    from rsed.context.alerts import episode_starts
    rng = np.random.default_rng(SEED)
    picks, thresholds = [], {}
    hosp_thr = json.loads(HOSPITAL.read_text())["Strix 2 int8"][HOSPITAL_DRAW]["thresholds"]
    scenes = {"Cafe", "CrowdedIndoor", "Elevator", "Restaurant"}
    groups = {
        "home": dict(mix=("sins_8k_test_mix_w2_h1", "feat_sins_8k_test_mix_w2_h1.npz", None),
                     bg=("sins_8k_test_stream_w2_h1", "feat_sins_8k_test_stream_w2_h1.npz", None), thr=None,
                     loud=ORDER, mid=["glass_break", "scream", "dog_bark"], misses=2, fas=3),
        "hospital": dict(mix=("cochl_full_test_mix_w2_h1", "feat_cochl_full_test_mix_w2_h1_hospital.npz", scenes),
                         bg=("cochl_full_test_stream_w2_h1", "feat_cochl_full_test_stream_w2_h1_hospital.npz", scenes),
                         thr=hosp_thr, loud=["glass_break", "scream", "alarm", "siren", "dog_bark"], mid=[], misses=0,
                         fas=2),
    }
    for group, g in groups.items():
        mix = load_windows(g["mix"][0], g["mix"][1], g["mix"][2])
        bg = load_windows(g["bg"][0], g["bg"][1], g["bg"][2])
        rules, cols = strix_rules(g["thr"])
        thresholds[group] = {k: [d["primary_threshold"], d["fallback_threshold"]] for k, d in rules.items()}
        keys, detected, fired = decide(mix, bg, rules, cols)
        ebr = np.array([r.ebr if r.ebr is not None else np.nan for r in mix.rows], float)
        clear = np.zeros(len(mix.rows), bool)  # true hazard above threshold in >= k + 1 windows of the event
        for k, d in rules.items():
            above = mix.probs(cols[k]) >= d["primary_threshold"]
            inside = (mix.start_s < mix.offset[mix.row]) & (mix.start_s + 2.0 > mix.onset[mix.row])
            counts = np.bincount(mix.row, weights=(above & inside).astype(float), minlength=len(mix.rows))
            clear |= (keys == k) & (counts >= d["rule"][0] + 1)
        for k in g["loud"]:
            rows = np.flatnonzero((keys == k) & np.isin(ebr, LOUD) & detected & clear)
            picks.append((group, "hit", mix.rows[int(rng.choice(rows))]))
        for k in g["mid"]:
            rows = np.flatnonzero((keys == k) & np.isin(ebr, MID))
            r = int(rng.choice(rows))
            picks.append((group, "hit" if detected[r] else "miss", mix.rows[r]))
        if g["misses"]:
            rows = np.flatnonzero(np.isin(keys, ORDER) & np.isin(ebr, LOUD) & ~detected)
            for r in rng.choice(rows, g["misses"], replace=False):
                picks.append((group, "miss", mix.rows[int(r)]))
        onsets = np.flatnonzero(episode_starts(fired.any(0), bg.row))
        for w in rng.choice(onsets, min(g["fas"], len(onsets)), replace=False):
            picks.append((group, "false_alarm", bg.rows[int(bg.row[w])], float(bg.start_s[w])))
        quiet = [r for r in range(len(bg.rows)) if not fired[:, bg.row == r].any()]
        picks.append((group, "quiet", bg.rows[int(rng.choice(quiet))], 0.0))
        print(f"{group}: {len(onsets)} false-alarm episodes on the background, {int(detected.sum())} detected rows")
    render(picks, thresholds)


# --------------------------------------------------------------------------------------------- render
def write_png(path: Path, rgb: np.ndarray) -> None:
    h, w, _ = rgb.shape
    raw = b"".join(b"\x00" + rgb[y].tobytes() for y in range(h))

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


# Sequential single-hue ramp (dataviz reference blue), surface -> dark.
RAMP = np.array([[0xfa, 0xfb, 0xf9], [0xb6, 0xd5, 0xf8], [0x6a, 0xab, 0xf1], [0x25, 0x7d, 0xe0],
                 [0x17, 0x57, 0xac], [0x0e, 0x3d, 0x7e]], float)


def spectrogram_png(path: Path, mel: np.ndarray) -> None:
    v = np.clip((mel - (-1.2)) / (2.0 - (-1.2)), 0, 1)[::-1]  # low frequencies at the bottom
    pos = v * (len(RAMP) - 1)
    i = np.minimum(pos.astype(int), len(RAMP) - 2)
    f = (pos - i)[..., None]
    rgb = (RAMP[i] * (1 - f) + RAMP[i + 1] * f).round().astype(np.uint8)
    write_png(path, np.repeat(rgb, 2, axis=0))


def render(picks, thresholds) -> None:
    import soundfile as sf
    import torch

    from rsed.context.windows import tile_starts
    from rsed.hazard_mix import EventAudio, band_limit, render as render_row
    from rsed.models.frontend import LogMelFrontend
    events = EventAudio({k: str(ROOT / v) for k, v in ROOTS.items()})
    fe = LogMelFrontend().eval()
    (OUT / "audio").mkdir(parents=True, exist_ok=True)
    (OUT / "images").mkdir(parents=True, exist_ok=True)
    examples = []
    for i, p in enumerate(picks):
        group, kind, row = p[:3]
        y, on, off = render_row(row, events)
        if row.condition.startswith("sins"):
            y = band_limit(y)
        pcm = np.clip(np.round(y * 32768.0), -32768, 32767).astype(np.int16)
        starts = [s / SR for s in tile_starts(len(pcm), WIN, HOP)]
        a = 0.0
        if len(p) > 3 and len(pcm) / SR > EXCERPT:  # long background: excerpt around the false-alarm onset
            a = float(np.clip(p[3] - 6.0, 0.0, len(pcm) / SR - EXCERPT))
        b = min(a + EXCERPT, len(pcm) / SR) if len(p) > 3 else len(pcm) / SR
        seg = pcm[int(a * SR):int(b * SR)]
        stem = f"{i:02d}-{group}-{kind}-{row.hazard or 'background'}"
        listen = seg.astype(np.float32) / 32768.0
        peak = float(np.abs(listen).max()) or 1.0
        sf.write(OUT / "audio" / f"{stem}.mp3", listen * (0.89 / peak), SR, format="MP3")
        with torch.inference_mode():
            mel = fe(torch.from_numpy(seg.astype(np.float32) / 32768.0)[None]).numpy()[0]
        spectrogram_png(OUT / "images" / f"{stem}.png", mel)
        examples.append({
            "id": stem, "group": group, "kind": kind, "hazard": row.hazard or None, "level_db": row.ebr,
            "scene": row.scene, "mix_id": row.mix_id, "background": row.bg_path.split("::")[-1].split("/")[-1],
            "event_source": row.event_source or None, "event_ref": row.event_ref or None,
            "duration": len(seg) / SR, "excerpt_start": a,
            "event": None if np.isnan(on) else [on - a, off - a],
            "window_starts": starts, "band_limited_8k": row.condition.startswith("sins"),
            "pcm_file": f"{stem}.npy"})
        (ROOT / "results/report_2026_11_30").mkdir(parents=True, exist_ok=True)
        np.save(ROOT / "results/report_2026_11_30" / f"{stem}.npy", pcm)  # the full clip for the board run
        print(f"  {stem}: {len(seg) / SR:.1f} s shown, {len(starts)} windows", flush=True)
    (OUT / "examples.json").write_text(json.dumps({"model": "Strix 2 (int8)", "hospital_draw": HOSPITAL_DRAW,
                                                   "hazards": ORDER, "thresholds": thresholds,
                                                   "examples": examples}, indent=1) + "\n")


# ---------------------------------------------------------------------------------------------- board
def board(group: str, port: str) -> None:
    from replay import Detector
    doc = json.loads((OUT / "examples.json").read_text())
    det = Detector(port)
    info = det.info()
    expect = "detector Strix 2 (hospital-like draw 2)\n" if group == "hospital" else "detector Strix 2\n"
    assert expect in info, info
    hazards = [l.split()[2] for l in info.splitlines() if l.startswith("hazard ")]
    assert hazards == doc["hazards"], hazards
    t0 = time.time()
    for ex in doc["examples"]:
        if ex["group"] != group:
            continue
        pcm = np.load(ROOT / "results/report_2026_11_30" / ex["pcm_file"])
        det.reset()
        got = []
        for a in range(0, len(pcm), HOP):
            r = det.audio(pcm[a:a + HOP], len(hazards))
            if r is not None:
                got.append(r)
        assert len(got) == len(ex["window_starts"]), (ex["id"], len(got), len(ex["window_starts"]))
        ex["board"] = [{"t": s - ex["excerpt_start"], "scores": [round(float(v), 5) for v in r["score"]],
                        "fired": [int(v) for v in r["fired"]], "onset": int(r["onset"]),
                        "ms": round((r["mel_us"] + r["invoke_us"] + r["detector_us"]) / 1000, 1)}
                       for s, r in zip(ex["window_starts"], got)]
        print(f"  {ex['id']}: {sum(w['onset'] for w in ex['board'])} alert onsets, "
              f"{sum(any(w['fired']) for w in ex['board'])} windows firing", flush=True)
    doc.setdefault("board_runs", {})[group] = {"detector": info.splitlines()[0], "seconds": round(time.time() - t0)}
    (OUT / "examples.json").write_text(json.dumps(doc, indent=1) + "\n")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=["select", "board"])
    ap.add_argument("--group", choices=["home", "hospital"])
    ap.add_argument("--port", default="/dev/ttyACM0")
    args = ap.parse_args()
    import os
    os.chdir(ROOT)
    select() if args.stage == "select" else board(args.group, args.port)


if __name__ == "__main__":
    main()
