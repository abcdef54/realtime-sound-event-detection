"""Build the step-2 test set: real 2 s windows from the SINS home test set, as 16-bit audio.

    PYTHONPATH=src .venv/bin/python rsed_c/host/make_testset.py

Windows come from the cached benchmark manifests (cache/v6/hazards_mn04_sins_8k_test_*_w2_h1.npz):
  * hazard windows: for every enabled hazard and every mixing level, `--per-cell` mixtures, each
    represented by the window that overlaps its event most;
  * background windows: `--background` random windows of the home test streams.
Each row is re-rendered exactly as the benchmark did (render() + 8 kHz band limit), cut at the
cached window start and stored as int16 (what a microphone delivers). For both deployed models the
FP32 PyTorch outputs on the int16 audio are stored as the reference, and the rendering is checked
against the cached FP32 AudioSet logits of the same windows.
Writes results/esp32_parity/testset.npz (gitignored).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import torch

from rsed.hazard_mix import EventAudio, HazardWindows, band_limit, render
from rsed.hazards import canonical_key, enabled_hazards
from rsed.models import EfficientATExtractor

sys.path.insert(0, str(Path(__file__).resolve().parent))
from deployed_heads import DEPLOYED, deployed_head, reference  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
ROOTS = {"fsd50k": "data/fsd50k", "esc50": "data/ESC-50-master", "aob": "data/aob"}
SR, WIN = 32000, 64000


def cache(model: str, part: str) -> HazardWindows:
    return HazardWindows.load(ROOT / f"cache/v6/hazards_{model}_sins_8k_test_{part}_w2_h1.npz")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--per-cell", type=int, default=4, help="mixtures per hazard and level")
    ap.add_argument("--background", type=int, default=120)
    ap.add_argument("--out", type=Path, default=ROOT / "results/esp32_parity/testset.npz")
    args = ap.parse_args()
    rng = np.random.default_rng(0)

    mix, stream = cache("mn04", "mix"), cache("mn04", "stream")
    picks = []  # (cache name, window index)
    keys = np.array([canonical_key(r.hazard) if r.hazard else "" for r in mix.rows])
    levels = np.array([r.ebr if r.ebr is not None else np.nan for r in mix.rows])
    for h in enabled_hazards():
        for lvl in sorted({float(v) for v in levels[keys == h.key] if not np.isnan(v)}):
            rows = np.flatnonzero((keys == h.key) & (levels == lvl))
            for r in rng.choice(rows, min(args.per_cell, len(rows)), replace=False):
                w = np.flatnonzero(mix.row == r)
                s = mix.start_s[w]
                overlap = np.minimum(s + 2.0, mix.offset[r]) - np.maximum(s, mix.onset[r])
                picks.append(("mix", int(w[np.argmax(overlap)])))
    for w in rng.choice(len(stream.row), args.background, replace=False):
        picks.append(("stream", int(w)))
    print(f"{len(picks)} windows: {sum(p[0] == 'mix' for p in picks)} hazard, {args.background} background")

    events = EventAudio({k: str(ROOT / v) for k, v in ROOTS.items()})
    src = {"mix": mix, "stream": stream}
    rendered: dict[tuple[str, int], np.ndarray] = {}
    audio = np.zeros((len(picks), WIN), np.int16)
    meta = []
    for i, (part, w) in enumerate(picks):
        hw = src[part]
        r = int(hw.row[w])
        if (part, r) not in rendered:
            row = hw.rows[r]
            y, _, _ = render(row, events)
            rendered[(part, r)] = band_limit(y)
        y = rendered[(part, r)]
        s = int(round(float(hw.start_s[w]) * SR))
        seg = y[s:s + WIN]
        seg = np.pad(seg, (0, WIN - len(seg)))
        audio[i] = np.clip(np.round(seg * 32768.0), -32768, 32767).astype(np.int16)
        row = hw.rows[r]
        meta.append({"part": part, "window": w, "mix_id": row.mix_id, "start_s": float(hw.start_s[w]),
                     "hazard": canonical_key(row.hazard) if row.hazard else "", "ebr": row.ebr})
        if len(rendered) > 64:  # stream files are long: keep memory bounded
            rendered.pop(next(iter(rendered)))
        if (i + 1) % 50 == 0:
            print(f"  rendered {i + 1}/{len(picks)}", flush=True)

    fe = EfficientATExtractor.from_pretrained("mn02", device="cpu").frontend
    with torch.inference_mode():
        x = torch.from_numpy(audio.astype(np.float32) / 32768.0)
        mel = np.concatenate([fe(x[i:i + 32]).numpy() for i in range(0, len(x), 32)])
    out = {"audio": audio, "mel": mel, "meta_json": np.array(json.dumps(meta))}
    report = {}
    for name, (model, method) in DEPLOYED.items():
        head = deployed_head(model, method)
        ref = reference(head, mel)
        out[f"{name}_direct"], out[f"{name}_supervised"] = ref["direct"], ref["supervised"]
        cached = np.stack([cache(model, p).logits[w, head["tags"]].astype(np.float32) for p, w in picks])
        diff = np.abs(cached - ref["direct"])
        report[name] = {"direct_logit_vs_cache_max": float(diff.max()), "direct_logit_vs_cache_mean": float(diff.mean())}
        print(f"{name}: rendering check, AudioSet logits vs cached benchmark: max |diff| {diff.max():.3f}, "
              f"mean {diff.mean():.4f}")
    out["report_json"] = np.array(json.dumps(report))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    np.savez(args.out, **out)
    print(f"wrote {args.out} ({len(picks)} windows)")


if __name__ == "__main__":
    main()
