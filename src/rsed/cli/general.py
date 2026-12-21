"""Inspect detector bundles and work with EfficientAT backbones."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

from .base import Command, add_model_args, command, load_model, positive_int
from ..packages import detector_names
from ..samples import SAMPLES
from ..detector import DEFAULT_BUNDLE, DetectorSpec, FeatureLayout, bundle_names, bundle_path


def _detector_info(name: str) -> dict:
    path = bundle_path(name)
    try:
        spec = DetectorSpec.load(path)
        layout = FeatureLayout.load(path / spec.feature_metadata)
    except (OSError, ValueError, KeyError) as exc:
        raise SystemExit(f"Cannot read detector {name!r}: {exc}") from exc
    return {
        "id": name, "name": spec.name, "default": name == DEFAULT_BUNDLE, "external": False, "runnable": True,
        "backbone": spec.backbone, "profiles": list(spec.sites), "features": layout.width,
        "window_seconds": spec.window_seconds, "hop_seconds": spec.hop_seconds,
        "hazards": spec.keys, "heads": list(spec.heads),
    }


def test_installed(name):
    from contextlib import closing
    from ..adapters import load_builtin
    from ..adapters.external import load_external
    from ..adapters.plugin import Plugin
    from ..sdk import check_detector

    with closing(load_builtin(name) if name in bundle_names() else load_external(name)) as detector:
        if isinstance(detector, Plugin):
            return detector.execute("test")
        return check_detector(detector, labels=detector.doc["labels"] if hasattr(detector, "doc") else None)


@command
class Detectors(Command):
    path = ("detectors",)
    working = "Working"
    help = "List, inspect, install, convert or remove detector packages"
    description = ("Run built-in, ONNX, TFLite or explicitly trusted Python detectors on CPU.\n"
                   "Validate checks the manifest and SHA-256 hashes without running the model.\n"
                   "Convert makes an INT8 copy of a float32 TFLite package for the ESP32.\n"
                   "'install demo' adds a small model that detects a 440 Hz tone.")
    examples = ("detectors", f"detectors {DEFAULT_BUNDLE}", "detectors --json", "detectors install demo",
                "detectors convert rsed_demo_tone --audio clip.wav",
                "detectors strix_4.0 --test", "detectors validate birds.zip", "detectors install birds.zip", "detectors remove birds")

    def add_arguments(self, p):
        p.add_argument("detector", nargs="?", metavar="ID|ACTION", help="Detector ID, validate, install, convert or remove")
        p.add_argument("target", nargs="?", metavar="PACKAGE", help="ZIP or folder for validate/install, ID for convert/remove")
        p.add_argument("--audio", type=Path, metavar="WAV", help="Typical recording for convert (default: the demo tone)")
        p.add_argument("--json", action="store_true", help="Print a JSON array or a single object for ID")
        mode = p.add_mutually_exclusive_group()
        mode.add_argument("--test", action="store_true", help="Execute SDK checks and measure file inference for ID")
        mode.add_argument("--trust-python", type=Path, metavar="PATH",
                          help="Allow this installed revision to run code with your permissions using a dedicated venv Python")
        mode.add_argument("--revoke", action="store_true", help="Withdraw Python execution permission for ID")

    def run(self, args):
        def usage_error(message):
            print(f"rsed detectors: {message}", file=sys.stderr)
            raise SystemExit(2)

        from ..packages import ACTIONS, discover, install_package, remove_package, validate_package
        action = args.detector
        if args.test or args.trust_python or args.revoke:
            if not action or action in ACTIONS or args.target:
                usage_error("Provide exactly one installed detector ID")
            try:
                if args.test:
                    report = test_installed(action)
                    print(json.dumps(report, indent=2) if args.json else
                          f"Passed  {action}  {report['latency_ms']:.2f} ms  "
                          f"RTF {report['real_time_factor']:.4f}  peak RSS {report['peak_rss_bytes']/2**20:.1f} MiB")
                else:
                    from ..adapters.plugin import set_trust
                    set_trust(action, args.trust_python)
                    status = "Revoked" if args.revoke else "Trusted"
                    print(json.dumps({"id": action, "status": status}) if args.json else f"{status}  {action}")
            except (OSError, TypeError, ValueError, RuntimeError, ImportError) as exc:
                raise SystemExit(f"Cannot check detector {action}: {exc}") from exc
            return
        if action in ACTIONS:
            if not args.target:
                usage_error(f"{action} requires a package or detector ID")
            try:
                if action == "remove":
                    remove_package(args.target)
                    doc = {"id": args.target}
                elif action == "convert":
                    from ..adapters.quantize import convert
                    if args.target not in (packages := discover()[0]):
                        raise ValueError(f"unknown package {args.target!r}")
                    doc, stats = convert(packages[args.target], args.audio)
                    print(f"Largest score difference {stats['max_error']:.4f} over {stats['windows']} windows", file=sys.stderr)
                else:
                    from ..demo import PACKAGE, mark_demo
                    source = Path(args.target).expanduser()
                    demo = args.target == "demo" and not source.exists()
                    doc = (validate_package if action == "validate" else install_package)(PACKAGE if demo else source)
                    if demo and action == "install":
                        mark_demo(doc)
            except (ValueError, OSError, RuntimeError) as exc:
                raise SystemExit(f"Cannot {action} detector: {exc}") from exc
            status = {"remove": "Removed", "validate": "Valid", "install": "Installed", "convert": "Converted"}[action]
            print(json.dumps(doc, indent=2) if args.json else f"{status}  {doc['id']}")
            return
        if args.target:
            usage_error("Unexpected package argument")
        packages, warnings = discover()
        for warning in warnings:
            print(f"Skipped detector package: {warning}", file=sys.stderr)
        if action and action not in bundle_names() and action not in packages:
            usage_error(f"Unknown detector {action!r}")
        names = [action] if action else bundle_names() + list(packages)
        from ..adapters.external import unavailable
        rows = []
        for name in names:
            if name in packages:
                reason = unavailable(packages[name])
                rows.append(dict(packages[name], external=True, runnable=not reason, unavailable=reason, default=False))
            else:
                rows.append(_detector_info(name))
        if args.json:
            print(json.dumps(rows[0] if args.detector else rows, indent=2))
            return
        if not rows:
            print("No detector bundles installed.")
            return
        if args.detector:
            d = rows[0]
            if d.get("external"):
                print(f"{d['name']} {d['version']}  ({d['id']})  ·  {d['unavailable'] or 'CPU'}")
                print(f"Runtime       {d['runtime']}")
                print(f"Audio         {d['audio']['sample_rate']} Hz, {d['audio']['channels']} channel(s)")
                print(f"Sounds        {', '.join(d['labels'])}")
                print(f"Model         {d['model']}")
                return
            print(d["name"] + (" (default)" if d["default"] else ""))
            print(f"Detector ID   {d['id']}")
            print(f"Backbone      {d['backbone']} ({d['features']} features per window)")
            print(f"Audio         {d['window_seconds']:g} s window, {d['hop_seconds']:g} s hop")
            print(f"Profiles      {', '.join(d['profiles'])}")
            print(f"Heads         {', '.join(d['heads'])}")
            print("Sounds        " + "\n              ".join(d["hazards"]))
            print(f"\n  rsed real-life run clip --model {d['id']}")
            return
        width = max(len("Detector ID"), *(len(d["id"]) for d in rows))
        print(f"{'Detector ID':<{width}}  Backbone  Features  Profiles")
        for d in rows:
            if d.get("external"):
                if d["id"] == next(iter(packages)):
                    print(f"\n{'External ID':<{width}}  Runtime   Version   Status")
                print(f"{d['id']:<{width}}  {d['runtime']:<8}  {d['version']:<8}  {d['unavailable'] or 'CPU'}")
                continue
            default = "  (default)" if d["default"] else ""
            print(f"{d['id']:<{width}}  {d['backbone']:<8}  {d['features']:>8}  {', '.join(d['profiles'])}{default}")
        print("\nUse 'rsed detectors ID' for details or 'rsed detectors --help' for package commands.")


@command
class Detect(Command):
    path = ("detect",)
    working = "Detecting sounds"
    help = "Detect events in one audio file without saving a recording"
    examples = ("detect --sample glass_break", "detect clip.wav", "detect clip.mp3 --json")

    def add_arguments(self, p):
        source = p.add_mutually_exclusive_group(required=True)
        source.add_argument("file", nargs="?", type=Path, metavar="FILE", help="Audio file, e.g. WAV, FLAC or MP3")
        source.add_argument("--sample", choices=SAMPLES, help="Try a bundled recording")
        p.add_argument("--model", default=DEFAULT_BUNDLE, choices=detector_names(), metavar="ID",
                       help="Detector from 'rsed detectors' (default: %(default)s)")
        p.add_argument("--json", action="store_true", help="Include scores and decisions for every window")

    def run(self, args):
        from ..audio import load_audio, to_int16
        from ..reallife.run import detect
        from ..recordings.store import SR, slug_of

        path = SAMPLES[args.sample] if args.sample else args.file
        if not path.is_file():
            raise SystemExit(f"Audio file not found: {path}")
        try:
            pcm = to_int16(load_audio(path, SR))
            doc = detect(args.model, pcm, slug=slug_of(path))
        except (OSError, RuntimeError, ValueError) as exc:
            raise SystemExit(f"Cannot analyse {path}: {exc}") from exc
        if args.json:
            print(json.dumps(doc))
            return
        from ..recordings.performance import describe
        print(describe(doc))
        if "episodes" not in doc:
            print(f"{args.model}  {len(pcm) / SR:.2f} s  {len(doc['events'])} events")
            for event in doc["events"]:
                print(f"  {event['start_s']:.3f}–{event['end_s']:.3f}s  {event['label']}")
            return
        print(f"{doc['model']}  {len(pcm) / SR:.2f} s")
        for site, alerts in doc["episodes"].items():
            print(f"{site}  {len(alerts)} alert(s)")
            for alert in alerts:
                print(f"  {alert['t_on']:.2f} s  {', '.join(alert['hazards'])}")


@command
class Models(Command):
    path = ("models",)
    help = "List EfficientAT backbones for AudioSet tagging"
    description = ("List pretrained backbones for 'rsed infer' and 'rsed download-model'.\n"
                   "For event detection on recordings, use 'rsed detectors'.")
    examples = ("models", "infer clip.wav --model mn04")

    def add_arguments(self, p):
        p.add_argument("--json", action="store_true", help="Print backbone metadata as a JSON array")

    def run(self, args):
        from ..config import MODEL_SPECS
        if args.json:
            print(json.dumps([{"id": s.name, "width_mult": s.width_mult, "audioset_map": s.audioset_map,
                               "checkpoint_file": s.checkpoint_file} for s in MODEL_SPECS.values()], indent=2))
            return
        for s in MODEL_SPECS.values():
            print(f"{s.name:6s} width={s.width_mult:<4} AudioSet mAP={s.audioset_map:.3f} {s.checkpoint_file}")


@command
class DownloadModel(Command):
    path = ("download-model",)
    working = "Downloading"
    help = "Download and verify an EfficientAT checkpoint"
    examples = ("download-model --model mn04",)

    def add_arguments(self, p):
        add_model_args(p, download_only=True)

    def run(self, args):
        from ..checkpoints import ensure_checkpoint
        from ..config import get_spec
        print(ensure_checkpoint(get_spec(args.model), args.checkpoint_dir))


@command
class Infer(Command):
    path = ("infer",)
    working = "Working"
    help = "Predict AudioSet labels for audio files or directories"
    description = ("Rank AudioSet labels for each recording as a whole.\n"
                   "For timestamped alerts, use 'rsed detect clip.wav'.")
    examples = ("infer clip.wav --model mn04 --top-k 5", "infer recordings/ --json")

    def add_arguments(self, p):
        p.add_argument("inputs", nargs="+", metavar="PATH", help="Audio files or directories to scan recursively")
        add_model_args(p)
        p.add_argument("--top-k", type=positive_int, default=10, metavar="N",
                       help="Labels per file (default: %(default)s)")
        p.add_argument("--json", action="store_true", help="Print predictions as a JSON array")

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
