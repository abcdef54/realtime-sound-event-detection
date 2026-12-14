"""Build an independent timing pass for the existing training review app."""
import csv
import hashlib
import json
import shutil
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np
import soundfile as sf

from replay import HERE, NORMAL_END, ROOT
from rsed.audio import load_audio, to_int16
from rsed.recordings import SR, write_json
from rsed.review.training_clips import OUT, prepare, prepare_glass

DEST = OUT / "glass_audit"


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def validation(rows):
    """Choose about 20% by recording using only label counts, never detector output."""
    groups = defaultdict(Counter)
    for r in rows:
        groups[r["recording"]][r["label"]] += 1
    total = sum(groups.values(), Counter())

    def distance(group):
        counts = sum((groups[k] for k in group), Counter())
        return sum((counts[k] / total[k] - 0.2) ** 2 for k in total)

    return set(min(combinations(sorted(groups), 4), key=distance))


def queue(r, trials):
    label = r["label"]
    old = r["clip"].startswith("FSD50K_")
    if label == "glass_break":
        if float(r["seconds"]) > 5:
            return "FSD50K dài" if old else "Kính vỡ dài"
        if trials and not sum(trials):
            return "Bỏ sót 10/10"
        if not any(r[s + "_glass_ends"] for s in ("home", "hospital")):
            return "FSD50K bỏ sót" if old else "Bỏ sót khi nghe riêng"
    elif old:
        return "FSD50K đổi nhãn" if r["home_glass_ends"] or r["hospital_glass_ends"] or float(r["seconds"]) > 5 else ""
    elif sum(trials) >= 8 or all("glass_break@" in r[f"{s}_{m}"] for s in ("home", "hospital")
                                 for m in ("file", "padded", "shifted")):
        return "Báo nhầm lặp lại"
    elif any(r[s + "_glass_ends"] for s in ("home", "hospital")) or sum(trials):
        return "Báo nhầm khác"
    elif label == "negative" and float(r["seconds"]) > 5:
        return "Âm dễ nhầm dài"
    return ""


def extract_false_alerts(index):
    """Keep model-selected windows separate from human annotations."""
    dest = DEST.parent / "glass_confusions"
    dest.mkdir(exist_ok=True)
    with (dest / "windows.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow("file fname split label sites start end".split())
        for c in index:
            if c["label"] not in ("negative", "normal"):
                continue
            ends = defaultdict(list)
            for site in ("home", "hospital"):
                for t in c[site].split():
                    ends[float(t)].append(site)
            if not ends:
                continue
            y = load_audio(c["path"], SR)
            for i, (t, sites) in enumerate(sorted(ends.items())):
                a, b = max(0, round((t - 2) * SR)), min(round(t * SR), round(c["limit"] * SR))
                name = f"{c['fname']}_{i}.wav"
                sf.write(dest / name, y[a:b], SR, subtype="FLOAT")
                w.writerow([name, c["fname"], c["split"], c["label"], " ".join(sites), a / SR, b / SR])


def main():
    DEST.mkdir(parents=True, exist_ok=True)
    new = read(HERE / "strix_3.6_clips.csv")
    old = read(HERE / "fsd50k_audit.csv")
    trials = defaultdict(list)
    for r in read(HERE / "isolated.csv"):
        trials[r["clip"]].append(int(r["clean"]))
    val = validation([r for r in new if r["clip"].startswith("DataSED_")])
    for label in ("glass_break", "negative", "normal"):
        names = [r["recording"] for r in new if r["label"] == label and r["clip"].startswith("FSDKaggle")]
        val.update(sorted(names, key=lambda n: hashlib.sha256(n.encode()).digest())[:round(len(names)/5)])
    media = {}
    for folder in ("glass_candidates", "glass_break"):
        d = OUT / folder
        if not (d / "manifest.json").exists():
            prepare_glass(d) if folder == "glass_candidates" else prepare("glass_break")
        for c in json.loads((d / "manifest.json").read_text())["clips"]:
            media[c["fname"]] = (d, c)
    rows = list(new)
    for r in old:
        key = r["fname"]
        rows.append(dict(r, clip="FSD50K_" + key, recording=key + ".wav", seconds=media[key][1]["duration"]))
    items, index, digests = [], [], set()
    for r in rows:
        name = r["clip"]
        source, stem = name.split("_", 1)
        d, meta = media[stem if source == "FSD50K" else name]
        folder = {"FSD50K": "fsd50k_train", "FSDKaggle2019": "review/train_noisy", "DataSED": "review/datased"}[source]
        path = ROOT / folder / (stem + ".wav")
        y = load_audio(path, SR)
        digest = hashlib.sha256(to_int16(y).tobytes()).digest()
        if digest in digests:
            raise ValueError(f"Duplicate PCM in {name}")
        digests.add(digest)
        audio, image = name + ".wav", name + ".png"
        sf.write(DEST / audio, y * (0.89 / max(float(np.abs(y).max()), 1e-6)), SR, subtype="PCM_16")
        shutil.copyfile(d / meta["image"], DEST / image)
        reason = queue(r, trials.get(name, []))
        split = "validation" if r["recording"] in val else "train"
        start = float(meta["start"] or 0) if source == "DataSED" else 0
        ends = {s: r[s + "_glass_ends"] for s in ("home", "hospital")}
        row = dict(fname=name, label=r["label"], recording=r["recording"], split=split, reason=reason,
                   path=str(path), offset=start, duration=len(y)/SR, limit=NORMAL_END.get(name, len(y)/SR),
                   isolated_hits=sum(trials[name]) if name in trials else "", home=ends["home"], hospital=ends["hospital"])
        index.append(row)
        items.append(dict(row, audio=audio, image=image, title=meta["title"], source=source,
                          labels=meta["labels"], license=meta["license"], used=[0, len(y)/SR],
                          description=meta.get("freesound", meta.get("description", ""))))
    priority = ["Kính vỡ dài", "Bỏ sót 10/10", "Báo nhầm lặp lại", "Bỏ sót khi nghe riêng", "Báo nhầm khác",
                "Âm dễ nhầm dài", "FSD50K dài", "FSD50K bỏ sót", "FSD50K đổi nhãn", ""]
    items.sort(key=lambda c: priority.index(c["reason"]))
    assert len(items) == len({c["fname"] for c in items}) == 518
    assert not ({c["recording"] for c in items if c["split"] == "train"} & val)
    write_json(DEST / "manifest.json", dict(audit=True, candidates=True, clips=items, hazard="glass_break",
               text={"name": "Kính vỡ", "keep": "Kính vỡ", "negative": "Dễ nhầm", "drop": "Bỏ"},
               watch=["Shatter", "Glass breaking"]))
    with (HERE / "audit_index.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(index[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(index)
    extract_false_alerts(index)
    print(Counter(c["reason"] for c in items))
    print(Counter((c["split"], c["label"]) for c in items))


if __name__ == "__main__":
    main()
