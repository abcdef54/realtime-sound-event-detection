"""Collect every number of the 2026-11-30 mentor report from the committed result files into one JSON.

    PYTHONPATH=src .venv/bin/python scripts/report_2026_11_30_data.py

No number in the report page is typed by hand: they come from this file
(research/model_timeline/web-reports/2026-11-30/data.json), from timeline-data.js (model history) and from
examples.json (listening examples, scripts/report_2026_11_30_examples.py). The source of each block is
recorded under "sources".
"""
from __future__ import annotations

import json
import re
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BR = ROOT / "research/benchmark_results"
OUT = ROOT / "research/model_timeline/web-reports/2026-11-30/data.json"


def load(path: Path):
    return json.loads(path.read_text())


def md_table(path: Path, heading: str) -> list[list[str]]:
    """Rows of the first Markdown table after `heading`."""
    lines = path.read_text().splitlines()
    i = next(n for n, l in enumerate(lines) if l.strip() == heading)
    rows = []
    for l in lines[i + 1:]:
        if l.startswith("|"):
            cells = [c.strip() for c in l.strip("|").split("|")]
            if not set("".join(cells)) <= set("-: "):
                rows.append(cells)
        elif rows:
            break
    return rows


def median_runs(runs: list[dict]) -> dict:
    fa = [r["false_alarms"] for r in runs]
    return {"loud": statistics.median(r["recall"][0] for r in runs),
            "mid": statistics.median(r["recall"][1] for r in runs),
            "zero_db": statistics.median(r["recall"][2] for r in runs),
            "false_alarms": statistics.median(fa), "fa_min": min(fa), "fa_max": max(fa), "draws": fa,
            "fa_per_hour": statistics.median(r["fa_per_hour"] for r in runs),
            "per_hazard_loud": {k: statistics.median(v for v in (r["per_hazard_recall"][k][0] for r in runs)
                                                     if v is not None)
                                for k in runs[0]["per_hazard_recall"]
                                if any(r["per_hazard_recall"][k][0] is not None for r in runs)}}


def main() -> None:
    d, src = {}, {}

    # step 1: speed on the board
    lat = load(BR / "esp32s3_latency/dcache64.json")
    lat32 = load(BR / "esp32s3_latency/dcache32.json")
    d["board"] = lat["board"]
    d["latency"] = [r for r in lat["results"]]
    d["latency_skips"] = lat["skips"]
    d["latency_dcache32"] = lat32["results"]
    d["profile"] = {m: {"optypes": [o for o in lat["optypes"] if o["model"] == f"{m}_w2s_backbone_int8"],
                        "first_conv_ms": next(l["ms"] for l in lat["layers"]
                                              if l["model"] == f"{m}_w2s_backbone_int8" and l["index"] == 1)}
                    for m in ("mn01", "mn02", "mn04")}
    src["latency"] = "research/benchmark_results/esp32s3_latency/dcache64.json, dcache32.json"
    export = ROOT / "results/tflite_w2s_neutral/report.json"
    if export.exists():
        e = load(export)
        d["export_w2s"] = {m: {"int8_kb": round(v["quant"]["int8"]["backbone_bytes"] / 1024),
                               "pc_tflm_arena_kb": round(v["quant"]["int8"]["tflm"]["min_arena_bytes"] / 1024),
                               "block_emb_cosine_int8": v["quant"]["int8"]["fidelity"]["block_emb"]["cos_mean"],
                               "fp32_kb": round(v["backbone_float32_bytes"] / 1024)}
                           for m, v in e["models"].items()}
        src["export_w2s"] = "results/tflite_w2s_neutral/report.json (python -m rsed.export, neutral calibration)"

    # step 2: same answers
    d["parity"] = load(BR / "esp32s3_parity/results.json")
    rows = md_table(BR / "esp32s3_parity/README.md", "**Board mel time, before and after optimization (full 2 s window):**")
    d["mel_stages"] = [{"stage": r[0], "first_ms": float(re.sub(r"[^\d.]", "", r[1])),
                        "final_ms": float(re.match(r"[\d.]+", r[2].replace("*", "")).group())} for r in rows[1:]]
    src["parity"] = "research/benchmark_results/esp32s3_parity/results.json"

    # step 3: the complete detector
    d["c_vs_python"] = load(BR / "esp32s3_detector/c_vs_python.json")
    d["replay"] = load(BR / "esp32s3_detector/replay_strix_2.json")
    src["detector"] = "research/benchmark_results/esp32s3_detector/{c_vs_python,replay_strix_2}.json"

    # int8: first run (Generation 1 deployed models)
    g1 = load(BR / "labelled_hazards/strix_int8_board_24h.json")
    d["gen1_int8"] = {m: {k: {"recall": v["recall"], "false_alarms": v["false_alarms"], "fa_per_hour": v["fa_per_hour"],
                              "per_hazard_loud": {h: r[0] for h, r in v["per_hazard_recall"].items()},
                              "per_hazard_false_alarms": v["per_hazard_false_alarms"]}
                          for k, v in res.items()} for m, res in g1.items()}
    src["gen1_int8"] = "research/benchmark_results/labelled_hazards/strix_int8_board_24h.json"
    for m in ("tyto", "strix"):
        f = load(ROOT / f"rsed_c/deployed/{m}_features.json")
        d.setdefault("features_export", {})[m] = {"block_rel_error": f["checks"]["int8_block_rel_error"],
                                                  "direct_range": f["checks"]["int8_direct_range"]}
        old = load(ROOT / f"rsed_c/deployed/{m}.json")
        q = old["int8"]["outputs"]["direct"]
        d["features_export"][m]["old_direct_range"] = [(-128 - q["zero_point"]) * q["scale"], (127 - q["zero_point"]) * q["scale"]]

    # Generation 2: heads
    g2 = load(BR / "labelled_hazards/gen2_heads_int8.json")
    d["gen2_variants"] = {k: {"recall": v["recall"], "false_alarms": v["false_alarms"], "fa_per_hour": v["fa_per_hour"],
                              "per_hazard_loud": {h: r[0] for h, r in v["per_hazard_recall"].items()}}
                          for k, v in g2.items()}
    d["holdout_all_scenes"] = load(BR / "labelled_hazards/gen2_heads/validation_selection.json")
    d["holdout_hospital"] = load(BR / "labelled_hazards/gen2_heads/hospital_holdout_selection.json")
    d["training_report"] = load(BR / "labelled_hazards/gen2_heads/training_report.json")
    src["gen2_heads"] = "research/benchmark_results/labelled_hazards/gen2_heads_int8.json, gen2_heads/*.json"

    # frozen Generation 2 models
    frozen = load(ROOT / "src/rsed/metadata/hazard_models/gen2_int8_site24h.json")
    d["frozen"] = {k: {"heads": [h for h, x in v["hazards"].items() if x["source"] == "head"], "sins": v["sins_24h"],
                       "rules": {h: x["rule"] for h, x in v["hazards"].items()}}
                   for k, v in frozen["models"].items()}
    src["frozen"] = "src/rsed/metadata/hazard_models/gen2_int8_site24h.json"

    # hospital-like CochlScene (reporting only)
    hosp = load(BR / "labelled_hazards/gen2_hospital_cochlscene.json")
    d["hospital"] = {k: median_runs(v) for k, v in hosp.items()}
    md = (BR / "labelled_hazards/gen2_hospital_cochlscene.md").read_text()
    d["hospital_test_hours"] = float(re.search(r"Test, ([\d.]+) h of background", md).group(1))
    src["hospital"] = "research/benchmark_results/labelled_hazards/gen2_hospital_cochlscene.json"

    # Generation 1 references copied from Markdown reports (no JSON exists)
    rows = md_table(BR / "labelled_hazards/strix_site_transfer.md", "## Published configurations")
    d["site_transfer_gen1"] = [{"calibration": r[0], "test": r[1], "loud": r[2], "mid": r[3], "zero_db": r[4],
                                "false_alarms": r[5], "fa_per_hour": r[6]} for r in rows[1:]]
    hc = BR / "labelled_hazards/strix_hospital_calibration_fp32.md"
    d["hospital_calibration_gen1"] = {
        "generic": [dict(zip(["backbone", "loud", "mid", "zero_db", "false_alarms", "fa_per_hour"], r))
                    for r in md_table(hc, "## Generic thresholds before site calibration")[1:]],
        "median": [dict(zip(["backbone", "hours", "loud", "mid", "zero_db", "false_alarms", "fa_per_hour"], r))
                   for r in md_table(hc, "## Median across five draws")[1:]]}
    src["hospital_calibration_gen1"] = "research/benchmark_results/labelled_hazards/strix_hospital_calibration_fp32.md (Strix base, FP32)"
    src["site_transfer_gen1"] = "research/benchmark_results/labelled_hazards/strix_site_transfer.md (MN04 Strix base, FP32)"

    # parameter counts of the backbones and of what the deployed models keep (needs torch + checkpoints)
    from rsed.hazard_head import LinearHead
    from rsed.models import EfficientATExtractor
    d["params"] = {}
    for name, model in (("Tyto 2", "mn02"), ("Strix 2", "mn04")):
        net = EfficientATExtractor.from_pretrained(model, device="cpu").net
        spec = frozen["models"][name]
        fc2 = net.classifier[5]
        heads = [k for k, x in spec["hazards"].items() if x["source"] == "head"]
        head_in = LinearHead.load(ROOT / "src/rsed/metadata/hazard_models" / spec["head_file"]).weight.shape[0]
        total = sum(p.numel() for p in net.parameters())
        fc2_n = sum(p.numel() for p in fc2.parameters())
        kept = (fc2.in_features + 1) * len(spec["direct_audioset_classes"])
        d["params"][model] = {"total": total, "audioset_head": fc2_n, "audioset_head_kept": kept,
                              "direct_classes": len(spec["direct_audioset_classes"]), "heads": len(heads),
                              "heads_params": (head_in + 1) * len(heads), "deployed": total - fc2_n + kept + (head_in + 1) * len(heads)}
    src["params"] = "EfficientAT checkpoints (rsed.models) + gen2_int8_site24h.json"

    d["sources"] = src
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n")
    print(f"wrote {OUT.relative_to(ROOT)} ({OUT.stat().st_size / 1024:.0f} KB): {', '.join(k for k in d if k != 'sources')}")


if __name__ == "__main__":
    main()
