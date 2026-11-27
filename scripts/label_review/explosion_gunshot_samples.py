"""Pick explosion and gunshot example clips (results/hazards/events.csv) for listening with review_server.py,
to judge the event data of the merged "Explosion / gunshot" hazard. Also adds the SINS home windows (first 24 h,
5 s) with the highest gunshot score of the deployed int8 model: the kitchen sounds that set the site threshold.

    python scripts/label_review/explosion_gunshot_samples.py      # -> results/hazard_review/explosion_gunshot/
    python scripts/label_review/review_server.py results/hazard_review/explosion_gunshot --port 8767
"""
import argparse
import csv
import html
import json
import random
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "anomaly_datasets"))
from split_zip import SplitZip, VolumeReader  # noqa: E402

OPTIONS = ["gunshot", "explosion", "fireworks", "other_impact", "not_blast", "unsure"]
GUN = [427, 428, 429, 430]


def clean(text: str, limit: int = 400) -> str:
    text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", text or ""))).strip()
    return text[:limit] + ("…" if len(text) > limit else "")


def fsd_zip(root: Path, split: str) -> SplitZip:
    stem = root / "downloads" / f"FSD50K.{split}_audio"
    n = len(list(stem.parent.glob(f"{stem.name}.z[0-9][0-9]")))
    return SplitZip(VolumeReader([Path(f"{stem}.z{i:02d}") for i in range(1, n + 1)] + [Path(f"{stem}.zip")]))


def kitchen_windows(n: int, out: Path) -> list[dict]:
    import datetime as dt

    import numpy as np
    import soundfile as sf
    sys.path.insert(0, str(ROOT / "src"))
    from rsed.hazard_eval import scores
    from rsed.hazard_mix import HazardWindows
    hw = HazardWindows.load(ROOT / "cache/calib_neutral/hazards_mn04-int8_sins_8k_tune_stream_w5_h2.5_first24h.npz")
    s = scores(hw, GUN)
    acts = []
    with open(ROOT / "data/sins/Node1/labels.csv") as f:
        for r in csv.DictReader(f, delimiter=";"):
            acts.append((r["Class"], dt.datetime.fromisoformat(r["Start time"][:19]), dt.datetime.fromisoformat(r["Stop time"][:19])))
    items, used = [], set()
    for i in np.argsort(-s):
        row = hw.rows[hw.row[i]]
        key = (row.bg_path, round(float(hw.start_s[i]) / 10))
        if key in used:
            continue  # overlapping window of an episode already taken
        used.add(key)
        m = re.search(r"_(\d{8})_(\d{6})_", row.bg_path)
        t = dt.datetime.strptime(m.group(1) + m.group(2), "%Y%m%d%H%M%S") + dt.timedelta(seconds=float(hw.start_s[i]))
        act = sorted({c for c, a, b in acts if a <= t <= b})
        y, sr = sf.read(ROOT / row.bg_path, dtype="float32")
        a = int(float(hw.start_s[i]) * sr)
        name = f"sins_{t:%m%d_%H%M%S}.wav"
        sf.write(out / "audio" / name, y[a:a + 5 * sr], sr)
        items.append({"id": name.removesuffix(".wav"), "audio": name, "suggested": "other_impact", "group": "kitchen",
                      "title": f"[tiếng trong nhà SINS] {t:%d/%m %H:%M:%S}: điểm gunshot {s[i]:.2f} (model MN04 int8, 5 s)",
                      "labels": act, "tags": [], "description": "Ordinary home audio (8 kHz) that the model scores as "
                      "gunshot; it sets the 24 h site threshold.", "license": "SINS", "uploader": ""})
        if len(items) == n:
            break
    return items


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--events", default="results/hazards/events.csv")
    ap.add_argument("--fsd-root", default="data/fsd50k")
    ap.add_argument("--aob-root", default="data/aob")
    ap.add_argument("--explosion", type=int, default=24)
    ap.add_argument("--gunshot-fsd", type=int, default=24)
    ap.add_argument("--gunshot-aob", type=int, default=8)
    ap.add_argument("--kitchen", type=int, default=6)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default="results/hazard_review/explosion_gunshot")
    args = ap.parse_args()
    out, fsd_root, rng = Path(args.out), Path(args.fsd_root), random.Random(args.seed)
    (out / "audio").mkdir(parents=True, exist_ok=True)
    ev = [r for r in csv.DictReader(open(args.events)) if r["hazard"] in ("gunshot", "explosion")]
    pick = lambda rows, k: rng.sample(rows, min(k, len(rows)))  # noqa: E731
    chosen = (pick([r for r in ev if r["hazard"] == "explosion"], args.explosion)
              + pick([r for r in ev if r["hazard"] == "gunshot" and r["source"] == "fsd50k"], args.gunshot_fsd)
              + pick([r for r in ev if r["hazard"] == "gunshot" and r["source"] == "aob"], args.gunshot_aob))
    info = {s: json.load(open(fsd_root / "FSD50K.metadata" / f"{s}_clips_info_FSD50K.json")) for s in ("dev", "eval")}
    gt = {s: {r["fname"]: r["labels"] for r in csv.DictReader(open(fsd_root / "FSD50K.ground_truth" / f"{s}.csv"))}
          for s in ("dev", "eval")}
    zips, items = {}, []
    for r in chosen:
        if r["source"] == "fsd50k":
            split, fname = r["clip_id"].split("/")
            zips.setdefault(split, fsd_zip(fsd_root, split))
            name = f"fsd_{split}_{fname}.wav"
            dst = out / "audio" / name
            if not dst.exists():
                dst.write_bytes(zips[split].read(r["ref"]))
            meta = info[split].get(fname, {})
            item = {"title": clean(meta.get("title", ""), 200), "tags": meta.get("tags", [])[:20],
                    "description": clean(meta.get("description", "")), "labels": gt[split][fname].split(","),
                    "license": meta.get("license", ""), "uploader": meta.get("uploader", "")}
        else:
            name = "aob_" + Path(r["ref"]).name
            if not (out / "audio" / name).exists():
                shutil.copy(Path(args.aob_root) / r["ref"], out / "audio" / name)
            item = {"title": Path(r["ref"]).name, "tags": [], "description": f"Dataset-AOB {r['ref']}",
                    "labels": [r["origin"]], "license": "", "uploader": ""}
        group = f"[{r['hazard']} · {r['source']} · {r['split']}]"
        items.append({"id": name.removesuffix(".wav"), "audio": name, "suggested": r["hazard"], "group": group,
                      **item, "title": f"{group} {item['title']}"})
    items += kitchen_windows(args.kitchen, out)
    (out / "items.json").write_text(json.dumps({"title": "Explosion / gunshot: nghe mẫu", "options": OPTIONS,
                                                "items": items}, indent=1, ensure_ascii=False))
    print(f"{len(items)} clips -> {out}")


if __name__ == "__main__":
    main()
