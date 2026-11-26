"""Pick FSD50K clips that may be smoke/fire, car or security alarms and extract them for listening.

FSD50K only has the parent label "Alarm" (telephones, ringtones, doorbells, alarm clocks, sirens, horns,
beeps... together), so the specific alarm types are found from the uploader's title, tags and description
(FSD50K.metadata/*_clips_info_FSD50K.json). Text matches are noisy; review them with review_server.py.

    python scripts/label_review/fsd50k_alarm_candidates.py            # -> results/hazard_review/fsd50k_alarm/
    python scripts/label_review/review_server.py results/hazard_review/fsd50k_alarm
"""
import argparse
import csv
import html
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "anomaly_datasets"))
from split_zip import SplitZip, VolumeReader  # noqa: E402

PATTERNS = {
    "smoke_fire_alarm": r"smoke[ -]?(alarm|detector)|fire[ -]?alarm|co[ -]detector|carbon monoxide",
    "car_alarm": r"car[ -]?alarm|vehicle alarm|anti[ -]?theft",
    "security_alarm": r"burglar|security alarm|intruder|house alarm|home alarm",
}
VOLUMES = {"dev": 6, "eval": 2}  # number of split-zip volumes (.z01.. + .zip)
OPTIONS = ["smoke_fire_alarm", "car_alarm", "security_alarm", "siren", "other_alarm", "not_alarm", "unsure"]


def clean(text: str, limit: int = 500) -> str:
    text = html.unescape(re.sub(r"<[^>]+>", " ", text or ""))
    text = re.sub(r"\s+", " ", text).strip()
    return text[:limit] + ("…" if len(text) > limit else "")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fsd-root", default="data/fsd50k")
    ap.add_argument("--out", default="results/hazard_review/fsd50k_alarm")
    args = ap.parse_args()
    root, out = Path(args.fsd_root), Path(args.out)
    vocab = {r[2]: r[1] for r in csv.reader(open(root / "FSD50K.ground_truth" / "vocabulary.csv"))}
    pp = json.load(open(root / "FSD50K.metadata" / "pp_pnp_ratings_FSD50K.json"))

    items = []
    for split in VOLUMES:
        info = json.load(open(root / "FSD50K.metadata" / f"{split}_clips_info_FSD50K.json"))
        for r in csv.DictReader(open(root / "FSD50K.ground_truth" / f"{split}.csv")):
            meta = info.get(r["fname"], {})
            text = " ".join([meta.get("title", ""), " ".join(meta.get("tags", [])), meta.get("description", "")]).lower()
            hits = [name for name, p in PATTERNS.items() if re.search(p, text)]
            if not hits:
                continue
            ratings = {vocab.get(m, m): v for m, v in pp.get(r["fname"], {}).items()}
            items.append({"id": f"{split}_{r['fname']}", "split": split, "fname": r["fname"],
                          "audio": f"{split}_{r['fname']}.wav", "suggested": hits[0], "matches": hits,
                          "title": clean(meta.get("title", ""), 200), "tags": meta.get("tags", [])[:25],
                          "description": clean(meta.get("description", "")), "labels": r["labels"].split(","),
                          "ratings": ratings, "license": meta.get("license", ""), "uploader": meta.get("uploader", "")})
    order = {k: i for i, k in enumerate(PATTERNS)}
    items.sort(key=lambda it: (order[it["suggested"]], it["split"], int(it["fname"])))

    audio_dir = out / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)
    for split, n in VOLUMES.items():
        want = {f"FSD50K.{split}_audio/{it['fname']}.wav": it for it in items if it["split"] == split}
        stem = root / "downloads" / f"FSD50K.{split}_audio"
        vols = [Path(f"{stem}.z{i:02d}") for i in range(1, n)] + [Path(f"{stem}.zip")]
        with VolumeReader(vols) as joined, SplitZip(joined) as z:
            for member, it in want.items():
                dst = audio_dir / it["audio"]
                if not dst.exists():
                    dst.write_bytes(z.read(member))
    (out / "items.json").write_text(json.dumps({"title": "FSD50K: which alarm is it?", "options": OPTIONS,
                                                "items": items}, indent=1, ensure_ascii=False))
    counts = {k: sum(it["suggested"] == k for it in items) for k in PATTERNS}
    print(f"{len(items)} candidates {counts} -> {out}/items.json, audio in {audio_dir}")


if __name__ == "__main__":
    main()
