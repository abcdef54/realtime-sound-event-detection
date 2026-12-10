"""General commands: models, download-model, infer."""
from __future__ import annotations

import json
import sys

import numpy as np

from .base import Command, add_model_args, command, load_model, positive_int


@command
class Models(Command):
    path = ("models",)
    help = "list supported pretrained models"

    def run(self, args):
        from ..config import MODEL_SPECS
        for s in MODEL_SPECS.values():
            print(f"{s.name:6s} width={s.width_mult:<4} AudioSet mAP={s.audioset_map:.3f} {s.checkpoint_file}")


@command
class DownloadModel(Command):
    path = ("download-model",)
    help = "download + verify a checkpoint"

    def add_arguments(self, p):
        add_model_args(p)

    def run(self, args):
        from ..checkpoints import ensure_checkpoint
        from ..config import get_spec
        print(ensure_checkpoint(get_spec(args.model), args.checkpoint_dir))


@command
class Infer(Command):
    path = ("infer",)
    help = "AudioSet tagging (top-k labels) for files / directories"

    def add_arguments(self, p):
        p.add_argument("inputs", nargs="+")
        add_model_args(p)
        p.add_argument("--top-k", type=positive_int, default=10)
        p.add_argument("--json", action="store_true")

    def run(self, args):
        import torch
        from ..audio import find_audio_files, load_audio
        from ..labels import audioset_names
        model = load_model(args)
        names = audioset_names()
        files = [f for inp in args.inputs for f in find_audio_files(inp)]
        if not files:
            sys.exit("no audio files found")
        results = []
        for f in files:
            wav = torch.from_numpy(load_audio(f, model.sample_rate))
            out = model.scene(wav)
            probs = torch.sigmoid(out["logits"][0]).cpu().numpy()
            top = np.argsort(-probs)[: args.top_k]
            results.append({"file": str(f), "duration_s": round(len(wav) / model.sample_rate, 3),
                            "top": [{"index": int(i), "label": names[i], "prob": round(float(probs[i]), 4)}
                                    for i in top]})
        if args.json:
            print(json.dumps(results, indent=2))
            return
        for r in results:
            print(f"\n{r['file']}  ({r['duration_s']} s)")
            for t in r["top"]:
                print(f"  {t['prob']:.3f}  {t['label']}")
