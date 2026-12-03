"""Run Strix 2 (int8) over a real-world recording and prepare it for the review app (tools/real_life_review).

    PYTHONPATH=src .venv-export/bin/python scripts/real_life_run.py prepare data/real_life/<file>.wav [--parts 10]
    PYTHONPATH=src .venv-export/bin/python scripts/real_life_run.py pc <slug> [--limit N]
    PYTHONPATH=src:<dir with pyserial> .venv-export/bin/python scripts/real_life_run.py board <slug>
        (board flashed with the detect app, RSED_DETECTOR=strix_2)

prepare: decodes the file as the model hears it (rsed.audio.load_audio: channel mean, soxr HQ to 32 kHz,
         then int16 as the board receives it; no 8 kHz band limit, that was only for the SINS renders), splits
         the display into equal parts and writes one MP3 (one gain for the whole file) and one log-mel image
         per part.
pc:      the whole recording as ONE stream (k-of-N and the accumulation history carry across the parts):
         Python mel -> TFLite Micro int8 feature model -> heads and AudioSet scores (check_detector.python_reference)
         -> decisions with the home thresholds (SINS 24 h) and with the hospital-like thresholds (CochlScene
         24 h, draw 2), both computed from the same scores.
board:   the same int16 audio streamed through the detect firmware in 1 s chunks without reset; the board's scores
         go through the same decision code for both threshold sets (the board's own home decisions are checked).
Output: results/real_life/<slug>/{pcm.npy, meta.json, part_XX.mp3, part_XX.png, model_pc.json, model_board.json}.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "rsed_c/host"))
sys.path.insert(0, str(ROOT / "rsed_c/tests"))
OUT = ROOT / "results/real_life"
FROZEN_FILES = {"Strix 2": ROOT / "src/rsed/metadata/hazard_models/gen2_int8_site24h.json",
                "Strix 2.1": ROOT / "src/rsed/metadata/hazard_models/strix21_int8_site24h.json",
                "Strix 2.2": ROOT / "src/rsed/metadata/hazard_models/strix22_int8_site24h.json",
                "Strix 3": ROOT / "src/rsed/metadata/hazard_models/strix3_int8_site24h.json",
                "Strix 3.1": ROOT / "src/rsed/metadata/hazard_models/strix31_int8_site24h.json",
                "Strix 3.2": ROOT / "src/rsed/metadata/hazard_models/strix32_int8_site24h.json"}
EXAMPLES = ROOT / "research/model_timeline/web-reports/2026-11-30/examples.json"
VIDS = ROOT / "research/real_vids.txt"
MODEL = "Strix 3.2"  # --model; Strix 3.2 = Strix 3.1 with explosion and fireworks merged (calibrated OR; 2026-12-03, PC only)
SR, WIN, HOP = 32000, 64000, 32000


def slug_of(path: Path) -> str:
    return re.sub(r"[^A-Za-z0-9_-]+", "_", path.stem)[:80]


def youtube(stem: str) -> str | None:
    for line in (VIDS.read_text().splitlines() if VIDS.exists() else []):
        fields = [f.strip() for f in re.split(r"\s+[-=](?=\s)", line)]  # "url - name" (or "= name"), "url - (m:ss - m:ss) ... - file.mp4"
        name = fields[-1] if len(fields) > 1 else ""
        if fields[0].startswith("http") and (name == stem or Path(name).stem == stem or name.startswith(stem + ".")):
            return fields[0]
    return None


def spec_of(base: bool = False) -> dict:
    """The frozen model; base=True keeps only the hazards scored by check_detector.python_reference."""
    spec = json.loads(FROZEN_FILES[MODEL].read_text())["models"][MODEL]
    if base:
        spec = {**spec, "hazards": {k: h for k, h in spec["hazards"].items() if h["source"] in ("head", "audioset")}}
    return spec


def threshold_sets() -> dict:
    """{set: {hazard: [primary, fallback]}}: home = frozen SINS 24 h, hospital = CochlScene 24 h draw 2."""
    spec = spec_of()
    if "hospital_like_draw2_thresholds" in spec:
        return {"home": {k: [h["primary_threshold"], h["fallback_threshold"]] for k, h in spec["hazards"].items()},
                "hospital": {k: list(v) for k, v in spec["hospital_like_draw2_thresholds"].items()}}
    th = json.loads(EXAMPLES.read_text())["thresholds"]
    assert all(th["home"][k] == [h["primary_threshold"], h["fallback_threshold"]] for k, h in spec["hazards"].items())
    return th


# ------------------------------------------------------------------------------------------- prepare
def prepare(src: Path, parts: int) -> None:
    import soundfile as sf
    import torch

    from report_2026_11_30_examples import spectrogram_png
    from rsed.audio import load_audio
    from rsed.models.frontend import LogMelFrontend
    y = load_audio(src, SR)
    pcm = np.clip(np.round(y * 32768.0), -32768, 32767).astype(np.int16)
    slug = slug_of(src)
    out = OUT / slug
    out.mkdir(parents=True, exist_ok=True)
    np.save(out / "pcm.npy", pcm)
    dur = len(pcm) / SR
    edges = np.linspace(0.0, dur, parts + 1)
    listen = pcm.astype(np.float32) / 32768.0
    gain = 0.89 / max(float(np.abs(listen).max()), 1e-6)  # one gain for the whole file
    fe = LogMelFrontend().eval()
    meta_parts = []
    for i in range(parts):
        a, b = int(round(edges[i] * SR)), int(round(edges[i + 1] * SR))
        seg = listen[a:b]
        sf.write(out / f"part_{i + 1:02d}.mp3", seg * gain, SR, format="MP3")
        with torch.inference_mode():
            mel = fe(torch.from_numpy(seg)[None]).numpy()[0]
        spectrogram_png(out / f"part_{i + 1:02d}.png", mel)
        meta_parts.append({"index": i + 1, "start": a / SR, "end": b / SR, "audio": f"part_{i + 1:02d}.mp3",
                           "image": f"part_{i + 1:02d}.png"})
        print(f"  part {i + 1}: {a / SR:.1f}-{b / SR:.1f} s", flush=True)
    meta = {"slug": slug, "source_file": str(src.relative_to(ROOT)) if src.is_relative_to(ROOT) else str(src),
            "title": src.stem, "youtube": youtube(src.stem), "duration": dur, "sample_rate": SR,
            "listening_gain": gain, "parts": meta_parts}
    (out / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False) + "\n")
    print(f"wrote {out.relative_to(ROOT)}: {dur:.1f} s, {parts} parts")


# ------------------------------------------------------------------------------------------ decisions
def decide(scores: np.ndarray, keys: list[str], rules: dict, thr: dict, fallback_rule: dict | None = None) -> dict:
    """Detector decisions of one continuous stream: fired (W, H) and alert onsets (W,). fallback_rule: the frozen
    model's "fallback_rule" (Strix 3.1), None = the original fallback."""
    from rsed.context.alerts import episode_starts
    from rsed.hazard_eval import kofn
    from strix_fallback import fallback_for
    fallback_score = fallback_for(fallback_rule)
    row = np.zeros(len(scores), np.int64)
    fired = np.zeros(scores.shape, bool)
    for i, k in enumerate(keys):
        t, u = thr[k]
        s = scores[:, i].astype(np.float32)
        q = kofn(s >= t, row, tuple(rules[k]))
        fired[:, i] = q | (fallback_score(s, row, q) >= u)
    return {"fired": fired, "onset": episode_starts(fired.any(1), row)}


def cry4_features(slug: str) -> np.ndarray:
    """int8 outputs as22, as24, as25, as38 of the cry4 feature model per window (Strix 3): from the TFLite Micro run of
    this script (features_cry4_pc.npy) or, for recordings run before, from the Generation 3 extraction (byte-identical
    pipeline, scripts/gen3_features.py)."""
    path = OUT / slug / "features_cry4_pc.npy"
    if not path.exists():
        with np.load(ROOT / f"results/gen3/feat_real_life__{slug}.npz") as z:
            np.save(path, z["cry4"])
    return np.load(path)


def dequant_cry4(c: np.ndarray, spec: dict) -> np.ndarray:
    feat = json.loads((ROOT / spec["feature_model_metadata"]).read_text())
    q = [feat["int8"]["outputs"][n] for n in feat["extra_outputs"]]
    return (c.astype(np.float32) - np.array([x["zero_point"] for x in q], np.float32)) * np.array([x["scale"] for x in q], np.float32)


def frozen_crying(raw: np.ndarray, spec: dict, slug: str | None = None) -> np.ndarray:
    """Adult crying score per window: the context head on [x_t, mean(x_{t-1}, x_t)] of one stream (Strix 3: x_t also
    holds the 4 crying / whimper / wail / groan outputs)."""
    import hazard_heads_int8_experiment as E
    from adult_cry_context import with_context
    from rsed.hazard_head import LinearHead
    _, scale, zp = E.columns(E.meta("strix"))
    x = (raw.astype(np.float32) - zp) * scale
    if spec["hazards"]["adult_cry"].get("extra_inputs") == "cry4":
        c = cry4_features(slug)
        assert len(c) == len(x), (len(c), len(x))
        x = np.hstack([x, dequant_cry4(c, spec)])
    head = LinearHead.load(FROZEN_FILES[MODEL].parent / spec["context_head_file"])
    z = head.logits(with_context(x, np.zeros(len(x), np.int64), spec["hazards"]["adult_cry"]["context_windows"]))[:, 0]
    return 1 / (1 + np.exp(-z))


def frozen_baby(raw: np.ndarray, spec: dict) -> np.ndarray:
    """Strix 2.2 baby cry score per window: the baby cry head on the window's features."""
    import hazard_heads_int8_experiment as E
    from rsed.hazard_head import LinearHead
    _, scale, zp = E.columns(E.meta("strix"))
    z = LinearHead.load(FROZEN_FILES[MODEL].parent / spec["baby_head_file"]).logits((raw.astype(np.float32) - zp) * scale)[:, 0]
    return 1 / (1 + np.exp(-z))


def add_crying(scores: np.ndarray, raw: np.ndarray, rules: dict, sets: dict) -> tuple[np.ndarray, list[str]]:
    """Strix 2 only: append the adult crying add-on (scripts/adult_cry_head.py: Strix int8 head, its rule, its home threshold and
    the hospital-like draw used by the board build) when it has been trained and calibrated."""
    cry = ROOT / "research/benchmark_results/labelled_hazards/adult_cry"
    if not (cry / "calibration.json").exists():
        return scores, []
    import hazard_heads_int8_experiment as E
    from rsed.hazard_head import LinearHead
    c = json.loads((cry / "calibration.json").read_text())["strix"]
    _, scale, zp = E.columns(E.meta("strix"))
    z = LinearHead.load(cry / "strix_int8.npz").logits((raw.astype(np.float32) - zp) * scale)[:, 0]
    rules["adult_cry"] = c["rule"]
    sets["home"]["adult_cry"] = c["home_sins_24h"]
    sets["hospital"]["adult_cry"] = c["hospital_draws"][c["hospital_board_draw"]]
    return np.column_stack([scores, 1 / (1 + np.exp(-z))]), ["adult_cry"]


def calibrated_or(raw: np.ndarray, spec: dict, name: str) -> np.ndarray:
    """Strix 3.2 explosion score with the offsets of threshold set `name`: sigmoid(max(z_e - c_e, z_f - c_f))."""
    import hazard_heads_int8_experiment as E
    h = spec["hazards"]["explosion"]
    off = h["offsets"] if name == "home" else spec["hospital_like_draw2_offsets"]["explosion"]
    _, scale, zp = E.columns(E.meta("strix"))
    x = (raw.astype(np.float32) - zp) * scale
    tags = spec["direct_audioset_classes"]
    z = [x[:, [len(x[0]) - len(tags) + tags.index(int(c.split(":")[1])) for c in h["parts"][p]]].max(1) for p in ("explosion", "fireworks")]
    return 1 / (1 + np.exp(-np.maximum(z[0] - off[0], z[1] - off[1])))


def write_model(slug: str, source: str, scores: np.ndarray, extra: dict, raw: np.ndarray | None = None) -> None:
    from rsed.context.windows import tile_starts
    spec = spec_of()
    keys = list(spec_of(base=True)["hazards"])
    sets = threshold_sets()
    rules = {k: h["rule"] for k, h in spec["hazards"].items()}
    if "adult_cry" in spec["hazards"]:  # Strix 2.1 / 2.2: part of the frozen model
        scores = np.column_stack([scores, frozen_crying(raw, spec, slug)])
        keys.append("adult_cry")
        if spec["hazards"].get("baby_cry", {}).get("source") == "baby_head":  # Strix 2.2: baby cry head
            scores = np.column_stack([scores, frozen_baby(raw, spec)])
            keys.append("baby_cry")
    elif raw is not None:
        scores, added = add_crying(scores, raw, rules, sets)
        keys += added
        if added:
            extra = {**extra, "add_on": {k: "scripts/adult_cry_head.py (computed on the PC from the int8 features)"
                                         for k in added}}
    by_set = {name: scores for name in sets}
    if spec["hazards"].get("explosion", {}).get("source") == "calibrated_or":  # Strix 3.2: the score depends on the site
        by_set = {name: np.column_stack([calibrated_or(raw, spec, name), scores]) for name in sets}
        keys = ["explosion"] + keys
    out = OUT / slug
    starts = [s / SR for s in tile_starts(len(np.load(out / "pcm.npy", mmap_mode="r")), WIN, HOP)][:len(scores)]
    rnd = lambda m: [[round(float(v), 6) for v in r] for r in m]  # noqa: E731
    doc = {"model": f"{MODEL} (int8)", "source": source, "hazards": keys,
           "rules": rules, "thresholds": sets,
           "window_seconds": WIN / SR, "hop_seconds": HOP / SR, "window_starts": starts,
           "scores": rnd(by_set["hospital"]), "decisions": {}, **extra}
    if any(by_set[a] is not by_set[b] for a in sets for b in sets):
        doc["scores_by_set"] = {name: rnd(m) for name, m in by_set.items()}
    for name, thr in sets.items():
        scores = by_set[name]
        d = decide(scores, keys, rules, thr, spec.get("fallback_rule"))
        arbs = spec.get("arbitration") or []
        for arb in ([arbs] if isinstance(arbs, dict) else arbs):
            # dog bark windows reported as adult crying (crying score >= theta), scream as baby cry (Strix 2.2)
            i, j = keys.index(arb["rename"]), keys.index(arb["to"])
            moved = d["fired"][:, i] & (scores[:, j] >= arb["theta"])
            d["fired"][moved, i] = False
            d["fired"][moved, j] = True
        doc["decisions"][name] = {"fired": d["fired"].astype(int).tolist(), "onset": d["onset"].astype(int).tolist()}
        print(f"  {name:8s}: {int(d['onset'].sum())} alert onsets, {int(d['fired'].any(1).sum())} windows firing; "
              + ", ".join(f"{k} {int(d['fired'][:, i].sum())}" for i, k in enumerate(keys) if d["fired"][:, i].any()))
    (out / f"model_{source}.json").write_text(json.dumps(doc) + "\n")
    print(f"wrote {(out / f'model_{source}.json').relative_to(ROOT)}")


# ------------------------------------------------------------------------------------------------ pc
def pc(slug: str, limit: int | None, rescore: bool = False) -> None:
    """Run the int8 feature model (TFLite Micro) on every window, or (rescore) reuse results/real_life/<slug>/features_pc.npy."""
    import torch
    from tflite_micro import runtime

    from check_detector import python_reference
    from rsed.context.windows import tile_starts
    from rsed.hazard_head import LinearHead
    from rsed.models.frontend import LogMelFrontend
    spec = spec_of(base=True)
    feat = json.loads((ROOT / spec["feature_model_metadata"]).read_text())
    head = LinearHead.load(FROZEN_FILES[MODEL].parent / spec["head_file"])
    keys = list(spec["hazards"])
    it = runtime.Interpreter.from_bytes((ROOT / spec["feature_model"]).read_bytes(), arena_size=4 << 20)
    q_in = feat["int8"]["input"]
    out_idx = [feat["int8"]["output_order"].index(n) for n in feat["block_order"] + ["direct"]]
    extra_idx = [feat["int8"]["output_order"].index(n) for n in feat.get("extra_outputs", [])]
    extra = []
    fe = LogMelFrontend().eval()
    pcm = np.load(OUT / slug / "pcm.npy")
    starts = tile_starts(len(pcm), WIN, HOP)[:limit]
    raw, t0 = [], time.time()
    if rescore:
        raw = list(np.load(OUT / slug / "features_pc.npy"))
        assert len(raw) == len(starts), (len(raw), len(starts))
        starts = []
    for n, s in enumerate(starts):
        w = pcm[s:s + WIN]  # the last window ends at the end of the file (tile_starts), as on the board
        with torch.inference_mode():
            mel = fe(torch.from_numpy(w.astype(np.float32) / 32768.0)[None]).numpy()[0]
        it.set_input((np.clip(np.round(mel / np.float32(q_in["scale"])) + q_in["zero_point"], -128, 127)
                      .astype(np.int8))[None, ..., None], 0)
        it.invoke()
        raw.append(np.concatenate([it.get_output(k).ravel() for k in out_idx]))
        if extra_idx:
            extra.append(np.concatenate([it.get_output(k).ravel() for k in extra_idx]))
        if (n + 1) % 50 == 0 or n + 1 == len(starts):
            el = time.time() - t0
            print(f"  {n + 1}/{len(starts)} windows, {el:.0f} s (about {el / (n + 1) * len(starts) / 60:.1f} min in all)",
                  flush=True)
    raw = np.stack(raw)
    ref = python_reference(spec, feat, head, raw, np.zeros(len(raw), np.int64))
    scores = np.stack([ref[k][0] for k in keys], 1)
    # the decision code of this script must equal check_detector's (home thresholds; both with the original fallback,
    # as the C detector, so this checks the shared code path, not Strix 3.1's fallback rule)
    home = decide(scores, keys, {k: h["rule"] for k, h in spec["hazards"].items()}, threshold_sets()["home"])
    assert np.array_equal(home["fired"], np.stack([ref[k][3] for k in keys], 1))
    if not rescore:
        np.save(OUT / slug / "features_pc.npy", raw)
        if extra:
            np.save(OUT / slug / "features_cry4_pc.npy", np.stack(extra))
    write_model(slug, "pc", scores, {"seconds": round(time.time() - t0)}, raw)


# --------------------------------------------------------------------------------------------- board
def board(slug: str, port: str) -> None:
    from replay import Detector
    spec = json.loads(FROZEN_FILES["Strix 2"].read_text())["models"]["Strix 2"]  # the firmware runs Strix 2
    keys = list(spec["hazards"])
    pcm = np.load(OUT / slug / "pcm.npy")
    det = Detector(port)
    info = det.info()
    assert "detector Strix 2\n" in info, info
    assert [l.split()[2] for l in info.splitlines() if l.startswith("hazard ")] == keys
    det.reset()
    got, t0 = [], time.time()
    for a in range(0, len(pcm), HOP):
        r = det.audio(pcm[a:a + HOP], len(keys))
        if r is not None:
            got.append(r)
        if (a // HOP + 1) % 60 == 0:
            print(f"  {a / SR / 60:.0f} min of audio, {time.time() - t0:.0f} s", flush=True)
    scores = np.stack([r["score"] for r in got])
    home = decide(scores, keys, {k: h["rule"] for k, h in spec["hazards"].items()},
                  {k: [h["primary_threshold"], h["fallback_threshold"]] for k, h in spec["hazards"].items()})
    b_fired = np.stack([r["fired"] for r in got])
    print(f"  board home decisions equal to this script's: {np.array_equal(home['fired'], b_fired)}")
    ms = [(r["mel_us"] + r["invoke_us"] + r["detector_us"]) / 1000 for r in got]
    extra = {"seconds": round(time.time() - t0), "board_ms_median": float(np.median(ms)),
             "board_home_decisions_equal": bool(np.array_equal(home["fired"], b_fired))}
    pcf = OUT / slug / "features_pc.npy"
    if pcf.exists():
        f_pc = np.load(pcf)
        f_b = np.stack([r["features"] for r in got])
        n = min(len(f_pc), len(f_b))
        extra["features_windows_not_bit_exact_vs_pc"] = int(np.count_nonzero(
            np.abs(f_b[:n].astype(int) - f_pc[:n].astype(int)).max(1)))
    feats = np.stack([r["features"] for r in got])
    if MODEL != "Strix 2":  # the board's int8 features through this model's heads (on the PC)
        from check_detector import python_reference
        from rsed.hazard_head import LinearHead
        sp = spec_of(base=True)
        ref = python_reference(sp, json.loads((ROOT / sp["feature_model_metadata"]).read_text()),
                               LinearHead.load(FROZEN_FILES[MODEL].parent / sp["head_file"]), feats,
                               np.zeros(len(feats), np.int64))
        scores = np.stack([ref[k][0] for k in sp["hazards"]], 1)
        extra["heads_on"] = "the board's int8 features, heads and decisions on the PC"
    write_model(slug, "board", scores, extra, feats)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=["prepare", "pc", "rescore", "board"])
    ap.add_argument("target", help="audio file (prepare) or slug (pc, rescore, board; 'all' = every prepared recording)")
    ap.add_argument("--parts", type=int, default=10)
    ap.add_argument("--limit", type=int, help="pc: first N windows only (speed test)")
    ap.add_argument("--port", default="/dev/ttyACM0")
    ap.add_argument("--model", default=MODEL, choices=list(FROZEN_FILES))
    a = ap.parse_args()
    globals()["MODEL"] = a.model
    if a.stage == "prepare":
        prepare(Path(a.target).resolve(), a.parts)
    elif a.stage in ("pc", "rescore"):
        for slug in ([d.name for d in sorted(OUT.iterdir()) if (d / "features_pc.npy").exists()] if a.target == "all" else [a.target]):
            print(f"== {slug}", flush=True)
            pc(slug, a.limit, rescore=a.stage == "rescore")
    else:
        board(a.target, a.port)


if __name__ == "__main__":
    main()
