"""Rebuild Tyto 3.6 from the released Tyto 3.5 model and the verified 3.5 dataset caches."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from rsed.build import data, extract
from rsed.build.export import export
from rsed.build.freeze import freeze
from rsed.build.recipe import TYTO_35, TYTO_36
from rsed.detector import DetectorSpec, bundle_path
from rsed.detector.spec import sha256

HERE = Path(__file__).resolve().parent


def project_features() -> None:
    bundle = bundle_path(TYTO_35.name)
    parent = DetectorSpec.load(bundle)
    base = json.loads((bundle / parent.feature_metadata).read_text())
    projected = json.loads(TYTO_36.feature_metadata.read_text())
    start, cols = 0, []
    for name, dim in zip(base["block_order"], base["block_dims"], strict=True):
        if name in projected["block_order"]:
            cols.extend(range(start, start + dim))
        start += dim
    cols.extend(range(start, start + len(base["direct_audioset_classes"])))
    parent_sha = parent.files_sha256[parent.feature_model]
    model_sha = sha256(TYTO_36.feature_model)
    for part in (*extract.dataset_parts(TYTO_36), *data.CRYING_PARTS):
        table = extract.table_of(part)
        keys = table.keys()
        original = extract.feature_file(TYTO_35, part)
        with np.load(original) as z:
            if "model_sha256" in z and str(z["model_sha256"]) != parent_sha:
                raise ValueError(f"{original}: cache belongs to another feature model")
            if str(z["manifest_sha256"]) != table.sha:
                raise ValueError(f"{original}: cache belongs to another manifest")
            windows = z["windows"]
            if "window_keys" in z:
                np.testing.assert_array_equal(keys[windows], z["window_keys"], err_msg=str(original))
            out = {TYTO_36.features_key: z[TYTO_35.features_key][:, cols], "cry4": z["cry4"],
                   "windows": windows, "window_keys": keys[windows], "manifest_sha256": table.sha,
                   "model_sha256": model_sha}
        path = extract.feature_file(TYTO_36, part)
        path.parent.mkdir(parents=True, exist_ok=True)
        temp = path.with_suffix(".tmp.npz")
        np.savez(temp, **out)
        temp.replace(path)
        print(f"{part}: projected {len(windows)} cached windows", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("project", "freeze"))
    args = parser.parse_args()
    if args.phase == "project":
        export(TYTO_36, cochlscene_root="")
        project_features()
    else:
        import torch

        torch.set_num_threads(1)
        print(freeze(TYTO_36, retrain=True, results_root=HERE.parent), flush=True)


if __name__ == "__main__":
    main()
