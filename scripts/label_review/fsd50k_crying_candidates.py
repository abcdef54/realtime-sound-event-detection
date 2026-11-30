"""Pick FSD50K clips of crying and extract them for listening (adult crying hazard + extra baby-cry data).

FSD50K has one label for all crying, "Crying_and_sobbing" (151 clips; no separate baby-cry label), so a by-ear
review sorts each clip into adult crying (the new hazard), baby / child crying (data for baby_cry), not crying,
or unsure, with an optional segment. Besides the labelled clips, clips carrying a human-voice label whose
title or tags say sob / weep / crying / wail / whimper are added (FSD50K misses some crying). Clips inside
music are left out. Review with review_server.py.

    .venv/bin/python scripts/label_review/fsd50k_crying_candidates.py     # -> results/hazard_review/fsd50k_crying/
    python3 scripts/label_review/review_server.py results/hazard_review/fsd50k_crying --port 8766
"""
import argparse
import csv
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "anomaly_datasets"))
from fsd50k_alarm_candidates import VOLUMES, clean  # noqa: E402
from split_zip import SplitZip, VolumeReader  # noqa: E402

OPTIONS = ["adult_cry", "baby_cry", "not_crying", "unsure"]
TEXT = re.compile(r"\b(sob\w*|weep\w*|crying|cries|sad cry|wail\w*|whimper\w*)\b")
BABY = re.compile(r"\b(baby|babies|infant|newborn|toddler|child|children|kid|kids|boy|girl)\b")
HUMAN = {"Human_voice", "Speech", "Female_speech_and_woman_speaking", "Male_speech_and_man_speaking", "Breathing",
         "Child_speech_and_kid_speaking", "Screaming", "Sigh"}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fsd-root", default="data/fsd50k")
    ap.add_argument("--out", default="results/hazard_review/fsd50k_crying")
    args = ap.parse_args()
    root, out = Path(args.fsd_root), Path(args.out)
    vocab = {r[2]: r[1] for r in csv.reader(open(root / "FSD50K.ground_truth" / "vocabulary.csv"))}
    pp = json.load(open(root / "FSD50K.metadata" / "pp_pnp_ratings_FSD50K.json"))

    items = []
    for split in VOLUMES:
        info = json.load(open(root / "FSD50K.metadata" / f"{split}_clips_info_FSD50K.json"))
        for r in csv.DictReader(open(root / "FSD50K.ground_truth" / f"{split}.csv")):
            labels = r["labels"].split(",")
            meta = info.get(r["fname"], {})
            words = " ".join([meta.get("title", ""), " ".join(meta.get("tags", []))]).lower()
            if "Music" in labels:
                continue
            if "Crying_and_sobbing" in labels:
                why = "label"
            elif TEXT.search(words) and HUMAN & set(labels):
                why = "text"
            else:
                continue
            text = words + " " + meta.get("description", "").lower()
            ratings = {vocab.get(m, m): v for m, v in pp.get(r["fname"], {}).items()}
            items.append({"id": f"{split}_{r['fname']}", "split": split, "fname": r["fname"],
                          "audio": f"{split}_{r['fname']}.wav", "found_by": why,
                          "suggested": "baby_cry" if BABY.search(text) else "adult_cry",
                          "title": clean(meta.get("title", ""), 200), "tags": meta.get("tags", [])[:25],
                          "description": clean(meta.get("description", "")), "labels": labels,
                          "ratings": ratings, "license": meta.get("license", ""), "uploader": meta.get("uploader", "")})
    # labelled clips first, adult suggestions before baby ones, then by split and id
    items.sort(key=lambda it: (it["found_by"] != "label", it["suggested"] != "adult_cry", it["split"], int(it["fname"])))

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
    (out / "items.json").write_text(json.dumps({"title": "FSD50K: người lớn khóc hay trẻ khóc?", "options": OPTIONS,
                                                "items": items}, indent=1, ensure_ascii=False))
    n = lambda **kw: sum(all(it[k] == v for k, v in kw.items()) for it in items)  # noqa: E731
    print(f"{len(items)} candidates: label {n(found_by='label')} (adult-suggested {n(found_by='label', suggested='adult_cry')}),"
          f" text {n(found_by='text')}; dev {n(split='dev')}, eval {n(split='eval')} -> {out}/items.json")


if __name__ == "__main__":
    main()
