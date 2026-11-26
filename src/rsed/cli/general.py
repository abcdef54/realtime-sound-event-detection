"""General commands: models, download-model, infer, embed."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

from .base import Command, add_extract_args, add_model_args, command, load_model


@command
class Models(Command):
    path = ("models",)
    help = "list supported pretrained models"

    def run(self, args):
        from ..config import DYMN_SPECS, MODEL_SPECS
        for s in MODEL_SPECS.values():
            print(f"{s.name:6s} width={s.width_mult:<4} AudioSet mAP={s.audioset_map:.3f} "
                  f"emb_dim={s.embedding_dim:<4} {s.checkpoint_file}  (HEAR config {s.hear_config_name})")
        for s in DYMN_SPECS.values():
            print(f"{s.name:6s} width={s.width_mult:<4} AudioSet mAP={s.audioset_map:.3f} "
                  f"{'':13}{s.checkpoint_file}  (teacher tagger, PC only: `rsed context --tagger {s.name}`)")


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
        p.add_argument("--top-k", type=int, default=10)
        p.add_argument("--json", action="store_true")
        p.add_argument("--save-embeddings", metavar="DIR", help="also save each clip embedding as DIR/<stem>.npy")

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
            if args.save_embeddings:
                out_path = Path(args.save_embeddings)
                out_path.mkdir(parents=True, exist_ok=True)
                np.save(out_path / (f.stem + ".npy"), out["embedding"][0].cpu().numpy())
        if args.json:
            print(json.dumps(results, indent=2))
            return
        for r in results:
            print(f"\n{r['file']}  ({r['duration_s']} s)")
            for t in r["top"]:
                print(f"  {t['prob']:.3f}  {t['label']}")


@command
class Embed(Command):
    path = ("embed",)
    help = "extract HEAR embeddings + logits for files / directories into .npz"

    def add_arguments(self, p):
        p.add_argument("inputs", nargs="+")
        p.add_argument("--out", required=True, help="output .npz (also used as cache)")
        p.add_argument("--clip-seconds", type=float, default=None,
                       help="pad/truncate every clip to this length (enables batching)")
        p.add_argument("--labels-from-dirs", action="store_true", help="label = name of the parent directory")
        add_model_args(p)
        add_extract_args(p)

    def run(self, args):
        from ..audio import find_audio_files
        from ..embeddings import AudioItem, extract_cached
        files = [f for inp in args.inputs for f in find_audio_files(inp)]
        if not files:
            sys.exit("no audio files found")
        label_names: list[str] = []
        if args.labels_from_dirs:
            label_names = sorted({f.parent.name for f in files})
            lut = {n: i for i, n in enumerate(label_names)}
            items = [AudioItem(f, label=lut[f.parent.name], key=str(f)) for f in files]
        else:
            items = [AudioItem(f, key=str(f)) for f in files]
        model = load_model(args)
        if args.clip_seconds is None and args.batch_size != 1:
            print("note: --clip-seconds not set -> variable lengths, using batch size 1 "
                  "(clips > 10 s are embedded as the mean over 10 s windows, as in EfficientAT_HEAR)",
                  file=sys.stderr)
        table = extract_cached(model, items, args.out, overwrite=args.overwrite, batch_size=args.batch_size,
                               num_workers=args.workers, clip_seconds=args.clip_seconds, label_names=label_names,
                               progress=not args.no_progress)
        print(f"embeddings {table.embeddings.shape}, logits {table.logits.shape} -> {args.out}")
