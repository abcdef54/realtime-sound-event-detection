"""Compare the C detector (built with gcc on the laptop) with the Python decision chain.

    PYTHONPATH=src .venv/bin/python rsed_c/tests/check_detector.py ["Strix 2" ...]

For every SINS test window (13.58 h home background + the hazard mixtures) the stored int8 outputs of the
board feature model (results/esp32_parity/feat_sins_8k_test_*.npz, from
scripts/hazard_heads_int8_experiment.py extract) go through the C detector and through Python
(LinearHead, hazard_eval.kofn, strix_fallback.fallback_score), with the frozen thresholds. Reports the
windows whose decisions differ, the score difference, and the false-alarm episodes on the background.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
FROZEN = ROOT / "src/rsed/metadata/hazard_models/gen2_int8_site24h.json"
PARTS = ["sins_8k_test_stream_w2_h1", "sins_8k_test_mix_w2_h1"]


def python_reference(spec, feat, head, raw, row):
    from rsed.hazard_eval import kofn
    from strix_fallback import fallback_score
    names = feat["block_order"] + ["direct"]
    scale, zp = [], []
    for n in names:
        q = feat["int8"]["outputs"][n]
        k = int(np.prod(q["shape"]))
        scale += [q["scale"]] * k
        zp += [q["zero_point"]] * k
    x = (raw.astype(np.float32) - np.asarray(zp, np.float32)) * np.asarray(scale, np.float32)
    z = head.logits(x)
    tags = spec["direct_audioset_classes"]
    direct = x[:, -len(tags):]
    out = {}
    for key, h in spec["hazards"].items():
        if h["source"] == "head":
            logit = z[:, list(head.keys).index(key)]
        else:
            logit = direct[:, [tags.index(int(c.split(":")[1])) for c in h["column"]]].max(1)
        s = (1.0 / (1.0 + np.exp(-logit.astype(np.float32)))).astype(np.float32)
        q = kofn(s >= h["primary_threshold"], row, tuple(h["rule"]))
        fb = fallback_score(s, row, q) >= h["fallback_threshold"]
        out[key] = (s, q, fb, q | fb)
    return out


def main() -> None:
    from rsed.context.alerts import episode_starts
    from rsed.hazard_head import LinearHead
    codenames = sys.argv[1:] or ["Strix 2", "Strix 2 All", "Tyto 2", "Tyto 2 All"]
    summary = {}
    frozen = json.loads(FROZEN.read_text())["models"]
    for codename in codenames:
        spec = frozen[codename]
        name = {"mn02": "tyto", "mn04": "strix"}[spec["backbone"]]
        feat = json.loads((ROOT / spec["feature_model_metadata"]).read_text())
        head = LinearHead.load(FROZEN.parent / spec["head_file"])
        subprocess.run([sys.executable, str(ROOT / "rsed_c/host/gen_detector.py"), codename], check=True,
                       capture_output=True)
        slug = codename.lower().replace(" ", "_")
        exe = ROOT / f"rsed_c/tests/detector_cli_{slug}"
        subprocess.run(["gcc", "-O2", "-std=c99", "-ffp-contract=off", "-Wall", "-Wextra", "-I", str(ROOT / "rsed_c/core"),
                        f"-DRSED_MODEL_HEADER=\"models/{slug}.h\"", f"-DRSED_CFG=rsed_cfg_{slug}",
                        str(ROOT / "rsed_c/core/rsed_detector.c"), str(ROOT / "rsed_c/tests/detector_cli.c"),
                        "-lm", "-o", str(exe)], check=True)
        raws, rows, bg_mask, off = [], [], [], 0
        for part in PARTS:
            with np.load(ROOT / f"results/esp32_parity/feat_{part}.npz") as z:
                raws.append(z[name])
            with np.load(ROOT / f"cache/v6/hazards_mn04_{part}.npz") as z:
                rows.append(z["row"].astype(np.int64) + off)
                off = int(rows[-1].max()) + 1
            bg_mask.append(np.full(len(raws[-1]), "stream" in part))
        raw, row, bg = np.concatenate(raws), np.concatenate(rows), np.concatenate(bg_mask)
        ref = python_reference(spec, feat, head, raw, row)
        H = len(spec["hazards"])
        with tempfile.TemporaryDirectory() as d:
            pin, pout = Path(d) / "in.bin", Path(d) / "out.bin"
            with open(pin, "wb") as f:
                np.array([len(raw), raw.shape[1]], np.int32).tofile(f)
                rec = np.zeros(len(raw), dtype=[("id", "<i4"), ("q", "i1", raw.shape[1])])
                rec["id"], rec["q"] = row, raw
                rec.tofile(f)
            subprocess.run([str(exe), str(pin), str(pout)], check=True)
            dt = np.dtype([("score", "<f4", H), ("fired", "u1", H), ("primary", "u1", H), ("fallback", "u1", H),
                           ("onset", "u1")])
            c = np.fromfile(pout, dt)
        keys = list(spec["hazards"])
        s_diff = max(float(np.abs(c["score"][:, i] - ref[k][0]).max()) for i, k in enumerate(keys))
        fired_py = np.stack([ref[k][3] for k in keys], 1)
        diff_windows = int(np.count_nonzero((c["fired"].astype(bool) != fired_py).any(1)))
        onset_py = episode_starts(fired_py.any(1), row)
        fa_c = int(c["onset"].astype(bool)[bg].sum())
        fa_py = int(onset_py[bg].sum())
        prim = int(np.count_nonzero(c["primary"].astype(bool) != np.stack([ref[k][1] for k in keys], 1)))
        fb = int(np.count_nonzero(c["fallback"].astype(bool) != np.stack([ref[k][2] for k in keys], 1)))
        summary[codename] = {"windows": int(len(raw)), "score_max_abs_diff": s_diff,
                             "windows_with_different_decision": diff_windows,
                             "onsets_differ": int(np.count_nonzero(c["onset"].astype(bool) != onset_py)),
                             "background_false_alarms_c": fa_c, "background_false_alarms_python": fa_py}
        print(f"{codename:12s}: {len(raw)} windows | score max |C - Python| {s_diff:.1e} | windows with a different "
              f"decision {diff_windows} (primary {prim}, fallback {fb}) | onsets differ "
              f"{int(np.count_nonzero(c['onset'].astype(bool) != onset_py))} | background false alarms C {fa_c} / "
              f"Python {fa_py}")
    if not sys.argv[1:]:
        write_summary(summary)


def write_summary(summary: dict) -> None:
    out = ROOT / "research/benchmark_results/esp32s3_detector/c_vs_python.json"
    out.write_text(json.dumps(summary, indent=2) + "\n")
    print("wrote", out)


if __name__ == "__main__":
    main()
