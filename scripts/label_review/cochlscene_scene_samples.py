"""Pick a few CochlScene TRAIN clips per scene (one per distinct user) for listening with review_server.py,
to judge which scenes are usable as hospital-like / indoor approximations. The Test split is never sampled:
it is the project's final test set.

    python scripts/label_review/cochlscene_scene_samples.py            # -> results/hazard_review/cochlscene_scenes/
    python scripts/label_review/review_server.py results/hazard_review/cochlscene_scenes --port 8766
"""
import argparse
import json
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "anomaly_datasets"))
from split_zip import SplitZip, VolumeReader  # noqa: E402

OPTIONS = ["use_hospital_like", "use_other", "not_use", "unsure"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default="/mnt/e/datasets/cochlscene")
    ap.add_argument("--per-scene", type=int, default=8)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default="results/hazard_review/cochlscene_scenes")
    args = ap.parse_args()
    root, out = Path(args.root), Path(args.out)
    vols = [root / f"CochlScene.z{i:02d}" for i in range(1, 6)] + [root / "CochlScene.zip"]
    with VolumeReader(vols) as joined, SplitZip(joined) as z:
        names = [n for n in z.namelist() if n.startswith("CochlScene/Train/") and n.endswith(".wav")]
        by_scene: dict[str, dict[str, list[str]]] = {}
        for n in names:
            scene, f = n.split("/")[2], n.split("/")[3]
            user = re.search(r"_user(\d+)_", f).group(1)
            by_scene.setdefault(scene, {}).setdefault(user, []).append(n)
        rng = random.Random(args.seed)
        items = []
        (out / "audio").mkdir(parents=True, exist_ok=True)
        for scene in sorted(by_scene):
            users = sorted(by_scene[scene])
            for user in rng.sample(users, min(args.per_scene, len(users))):
                member = rng.choice(sorted(by_scene[scene][user]))
                fname = member.split("/")[-1]
                dst = out / "audio" / fname
                if not dst.exists():
                    dst.write_bytes(z.read(member))
                items.append({"id": fname.removesuffix(".wav"), "audio": fname, "suggested": scene,
                              "title": f"{scene} — user {user}", "labels": [scene], "tags": [],
                              "description": f"CochlScene Train: {member}", "license": "CC BY-SA 3.0",
                              "uploader": f"user{user}"})
    (out / "items.json").write_text(json.dumps({"title": "CochlScene: scene có dùng được không?", "options": OPTIONS,
                                                "items": items}, indent=1, ensure_ascii=False))
    print(f"{len(items)} clips from {len(by_scene)} scenes -> {out}")


if __name__ == "__main__":
    main()
