"""`rsed context ...`: scene-event matrix P(event | scene) for contextual anomaly detection.

    rsed context all                       # extract (cached) -> matrix -> ASC CV check -> TUT Rare evaltest AUC
    rsed context extract --sets asc2016-dev rare-evaltest
    rsed context matrix  --from asc2016-dev
    rsed context asc-cv
    rsed context quality                   # held-out checks of P(e|c): false alarms, out-of-place, loglik
    rsed context alerts --taggers mn02 mn04   # tagger-only alerts, anomaly-benchmark protocol (1 s, FA/h budgets)
    rsed context vocab-normality --scene home # which FSD50K classes are ordinary in a scene
    rsed context rare-eval --eval-set rare-evaltest

Defaults: teacher tagger dymn20, 10 s windows without overlap. For an on-device tagger use e.g.
`--tagger mn04 --window-seconds 1` (the matrix must match the window length used on the device).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from .base import Command, command, group

group("context", "scene-event matrix P(event | scene) for contextual anomaly detection")

ASC_SETS = {"asc2016-dev": "dev", "asc2016-eval": "eval"}
RARE_SETS = {"rare-devtrain": "devtrain", "rare-devtest": "devtest", "rare-evaltest": "evaltest"}
ALL_SETS = list(ASC_SETS) + list(RARE_SETS)


def load_set(args, name: str):
    """-> (clips, AudioItems, clip_seconds)."""
    if name in ASC_SETS:
        from ..datasets.tut_asc2016 import CLIP_SECONDS, TUTASC2016Dataset
        ds = TUTASC2016Dataset(args.asc_root)
    else:
        from ..datasets.tut_rare2017 import CLIP_SECONDS, TUTRare2017Dataset
        ds = TUTRare2017Dataset(args.rare_root)
    clips = ds.load(ASC_SETS.get(name) or RARE_SETS[name])
    return clips, ds.to_items(clips), CLIP_SECONDS


class _ContextCommand(Command):
    def add_arguments(self, p):
        from ..context import ESTIMATORS
        from ..taggers import tagger_names
        p.add_argument("--tagger", default="dymn20", choices=tagger_names(),
                       help="dymn20 = offline teacher (default); mn01..mn10 = on-device candidates")
        p.add_argument("--device", default="auto")
        p.add_argument("--precision", default="fp32", choices=["fp32", "fp16"])
        p.add_argument("--checkpoint-dir", default=None)
        p.add_argument("--window-seconds", type=float, default=10.0)
        p.add_argument("--hop-seconds", type=float, default=None, help="default: = window (no overlap)")
        p.add_argument("--asc-root", default="data/tut_asc2016")
        p.add_argument("--rare-root", default="data/tut_rare2017")
        p.add_argument("--cache-dir", default="cache")
        p.add_argument("--out-dir", default=None, help="default results/context_<tagger>_w<W>s")
        p.add_argument("--batch-size", type=int, default=4, help="clips decoded per batch")
        p.add_argument("--max-windows", type=int, default=16, help="windows per forward pass (GPU memory)")
        p.add_argument("--workers", type=int, default=2)
        p.add_argument("--max-rss-mb", type=float, default=3000)
        p.add_argument("--overwrite", action="store_true", help="re-extract even if a matching cache exists")
        p.add_argument("--no-progress", action="store_true")
        p.add_argument("--estimator", default="occurrence", choices=ESTIMATORS)
        p.add_argument("--threshold", type=float, default=0.2, help="detection threshold of the occurrence estimator")
        p.add_argument("--alpha", type=float, default=1.0, help="smoothing strength (pseudo-windows)")
        p.add_argument("--keep-error-windows", action="store_true",
                       help="keep windows overlapping annotated recording errors (TUT ASC 2016 error.txt)")

    # ---------------------------------------------------------------- helpers
    @staticmethod
    def hop(args) -> float:
        return args.hop_seconds or args.window_seconds

    def out_dir(self, args) -> Path:
        return Path(args.out_dir or f"results/context_{args.tagger}_w{args.window_seconds:g}s")

    def cache_path(self, args, name: str) -> Path:
        return Path(args.cache_dir) / f"ctx_{name}_{args.tagger}_w{args.window_seconds:g}s_h{self.hop(args):g}s.npz"

    def windows(self, args, name: str):
        """-> (clips, WindowTable) for a dataset, extracting it if the cache is missing."""
        from ..config import DYMN_SPECS, MODEL_SPECS
        from ..context import extract_windows_cached
        from ..models.extractor import resolve_device
        from ..taggers import load_tagger
        clips, items, clip_seconds = load_set(args, name)
        spec = DYMN_SPECS.get(args.tagger) or MODEL_SPECS[args.tagger]
        fp16 = args.precision == "fp16" and resolve_device(args.device).type == "cuda"
        table = extract_windows_cached(
            lambda: load_tagger(args.tagger, args.device, args.checkpoint_dir, args.precision), items,
            self.cache_path(args, name), overwrite=args.overwrite, tagger_name=args.tagger,
            checkpoint_sha256=spec.sha256, precision="fp16-autocast" if fp16 else "fp32",
            clip_seconds=clip_seconds, window_seconds=args.window_seconds, hop_seconds=self.hop(args),
            batch_size=args.batch_size, max_windows=args.max_windows, num_workers=args.workers,
            progress=not args.no_progress, extra_meta={"set": name})
        if table.meta.get("load_errors"):
            raise SystemExit(f"{len(table.meta['load_errors'])} files of {name} failed to load; fix them first")
        return clips, table

    def matrix_kwargs(self, args) -> dict:
        return dict(estimator=args.estimator, threshold=args.threshold, alpha=args.alpha,
                    drop_error_windows=not args.keep_error_windows)

    def build_matrix(self, args, sources: list[str], exclude: set[str] | None = None):
        """Matrix from one or more ASC sets, without the clips of the `exclude` recordings."""
        from ..context import WindowTable, build_matrix, exclude_recordings
        from ..datasets.tut_asc2016 import SCENES
        loaded = [self.windows(args, name) for name in sources]
        clips = [c for cl, _ in loaded for c in cl]
        table = WindowTable.concat([t for _, t in loaded])
        mask = exclude_recordings(clips, exclude or set())
        mat = build_matrix(table, clips, list(SCENES), mask, **self.matrix_kwargs(args))
        mat.meta |= {"sources": sources, "n_excluded_clips": int((~mask).sum())}
        return mat

    def run_asc_cv(self, args) -> dict:
        from ..context import asc_cross_validation
        from ..context.report import asc_section
        from ..datasets.tut_asc2016 import SCENES
        clips, table = self.windows(args, "asc2016-dev")
        cv = asc_cross_validation(table, clips, list(SCENES), **self.matrix_kwargs(args))
        out = self.out_dir(args)
        out.mkdir(parents=True, exist_ok=True)
        (out / "asc_cv.json").write_text(json.dumps(cv, indent=2))
        print(asc_section(cv))
        return cv

    def run_quality(self, args) -> list[tuple[str, dict]]:
        """Held-out quality of the matrix: 4-fold CV on ASC 2016 dev, plus dev -> `--quality-test` sets."""
        from ..context import quality_cv, quality_holdout
        from ..datasets.tut_asc2016 import SCENES
        scenes = list(SCENES)
        clips, table = self.windows(args, "asc2016-dev")
        out = self.out_dir(args)
        out.mkdir(parents=True, exist_ok=True)
        results = [("TUT ASC 2016 dev, 4-fold CV", quality_cv(table, clips, scenes, **self.matrix_kwargs(args)))]
        for name in args.quality_test:
            tclips, ttable = self.windows(args, name)
            results.append((f"TUT ASC 2016 dev -> {name.split('-')[-1]}",
                            quality_holdout(table, clips, ttable, tclips, scenes, setup=f"matrix from all of "
                                            f"asc2016-dev, tested on {name}", **self.matrix_kwargs(args))))
        (out / "quality.json").write_text(json.dumps({t: r for t, r in results}, indent=2))
        return results

    def run_rare_eval(self, args):
        """-> (matrix built without the evaluation backgrounds, results)."""
        from ..context import rare_context_eval
        from ..context.report import rare_section
        mixtures, table = self.windows(args, args.eval_set)
        mat = self.build_matrix(args, args.sources, self.background_exclusion(args, mixtures))
        res = rare_context_eval(mat, table, mixtures)
        res["matrix"] = mat.meta
        tune = getattr(args, "tune_set", None)
        if tune and tune != args.eval_set:
            from ..context.evaluate import detection_eval
            tmix, ttable = self.windows(args, tune)
            tmat = self.build_matrix(args, args.sources, self.background_exclusion(args, tmix))
            res["detection"] = detection_eval((tmat, ttable, tmix), (mat, table, mixtures))
            res["detection"]["tune_set"] = tune
        out = self.out_dir(args)
        out.mkdir(parents=True, exist_ok=True)
        (out / f"{args.eval_set}.json").write_text(json.dumps(res, indent=2))
        from ..labels import audioset_names
        print(rare_section(res, RARE_SETS[args.eval_set], audioset_names()))
        return mat, res

    def background_exclusion(self, args, mixtures) -> set[str]:
        """ASC recordings to keep out of a matrix used on `mixtures`. Matches every background with its
        ASC clip on each available ASC split, checks that the scene labels agree, and maps renamed
        evaluation clips to their original recording."""
        from ..context import background_recordings, check_background_scenes
        from ..datasets.tut_asc2016 import load_clips
        asc = []
        for split in ("dev", "eval"):
            try:
                clips = load_clips(args.asc_root, split, check_audio=False)
            except FileNotFoundError:
                continue
            r = check_background_scenes(mixtures, clips)
            if r["mismatched"]:
                raise SystemExit(f"background scene mismatch against TUT ASC 2016 {split}: {r}")
            if r["checked"]:
                print(f"backgrounds: {r['checked']}/{len(mixtures)} mixtures matched to TUT ASC 2016 {split} clips, "
                      "scenes agree")
            asc += clips
        recs = background_recordings(mixtures, asc)
        print(f"excluding {len(recs)} ASC recordings used as backgrounds")
        return recs

    def save_matrix(self, args, mat) -> Path:
        from ..labels import audioset_names
        out = self.out_dir(args)
        names = audioset_names()
        mat.save(out / "matrix.npz")
        mat.write_csv(out / "matrix_prob.csv", names, "prob")
        mat.write_csv(out / "matrix_occurrence.csv", names, "occurrence")
        mat.write_csv(out / "matrix_mean_prob.csv", names, "mean_prob")
        return out

    def guard(self, args) -> None:
        from ..memguard import start_memory_guard
        start_memory_guard(args.max_rss_mb)


@command
class ContextExtract(_ContextCommand):
    path = ("context", "extract")
    help = "per-window AudioSet logits for TUT ASC 2016 / TUT Rare 2017 sets (cached)"

    def add_arguments(self, p):
        super().add_arguments(p)
        p.add_argument("--sets", nargs="+", default=["asc2016-dev", "rare-evaltest"], choices=ALL_SETS)

    def run(self, args):
        self.guard(args)
        for name in args.sets:
            clips, table = self.windows(args, name)
            print(f"{name}: {len(clips)} clips, {len(table.clip)} windows of {args.window_seconds:g} s "
                  f"({table.meta['extract_seconds']:.0f} s extraction when built)")


@command
class ContextMatrix(_ContextCommand):
    path = ("context", "matrix")
    help = "build the scene-event matrix from TUT ASC 2016 (writes matrix.npz + CSVs)"

    def add_arguments(self, p):
        super().add_arguments(p)
        p.add_argument("--from", dest="sources", nargs="+", default=["asc2016-dev"], choices=list(ASC_SETS))
        p.add_argument("--exclude-backgrounds-of", nargs="*", default=[], choices=list(RARE_SETS),
                       help="drop the ASC recordings used as backgrounds of these TUT Rare sets (no leakage)")

    def run(self, args):
        from ..datasets.tut_rare2017 import load_mixtures
        from ..labels import audioset_names
        self.guard(args)
        exclude = set().union(*(self.background_exclusion(args, load_mixtures(args.rare_root, RARE_SETS[s],
                                                                               check_audio=False))
                                for s in args.exclude_backgrounds_of))
        mat = self.build_matrix(args, args.sources, exclude)
        out = self.save_matrix(args, mat)
        for scene, evs in mat.top_events(audioset_names(), k=5).items():
            print(f"{scene:<17} " + "; ".join(f"{e['label']} ({e['p']:.2f}, x{e['lift']:.1f})" for e in evs))
        print(f"\nwrote {out}/matrix.npz and matrix_*.csv")


@command
class ContextAscCV(_ContextCommand):
    path = ("context", "asc-cv")
    help = "sanity check: naive-Bayes scene classification from the matrix, TUT ASC 2016 dev 4-fold CV"

    def run(self, args):
        self.guard(args)
        self.run_asc_cv(args)


def _tune_args(p):
    p.add_argument("--tune-set", default="rare-devtest", choices=[*RARE_SETS, ""],
                   help="set on which detection thresholds are chosen (max F1) before scoring --eval-set; '' = skip")


def _quality_args(p):
    p.add_argument("--quality-test", nargs="*", default=["asc2016-eval"], choices=["asc2016-eval"],
                   help="extra held-out sets for the quality check (matrix from all of asc2016-dev)")


@command
class ContextQuality(_ContextCommand):
    path = ("context", "quality")
    help = "held-out quality of P(e|c): false alarms on normal audio, out-of-place AUC, loglik, learning curve"

    def add_arguments(self, p):
        super().add_arguments(p)
        _quality_args(p)

    def run(self, args):
        from ..context.report import quality_section
        from ..labels import audioset_names
        self.guard(args)
        names = audioset_names()
        text = "\n\n".join(quality_section(r, names, t) for t, r in self.run_quality(args))
        (self.out_dir(args) / "quality.md").write_text(text + "\n")
        print(text)
        print(f"\nwrote {self.out_dir(args)}/quality.md, quality.json")


@command
class ContextAlerts(_ContextCommand):
    path = ("context", "alerts")
    help = "tagger-only alert detection on TUT Rare with the anomaly-benchmark protocol (FA/h budgets, P/R/F1)"

    def add_arguments(self, p):
        super().add_arguments(p)
        p.set_defaults(window_seconds=1.0, hop_seconds=0.5)
        p.add_argument("--taggers", nargs="+", default=["mn02", "mn04"])
        p.add_argument("--tune-set", default="rare-devtest", choices=list(RARE_SETS))
        p.add_argument("--eval-set", default="rare-evaltest", choices=list(RARE_SETS))
        p.add_argument("--budgets", nargs="+", type=float, default=[3.0, 6.0, 12.0], help="false alarms per hour")

    def run(self, args):
        from ..context.alerts import alert_benchmark, alert_section
        self.guard(args)
        results = {}
        for tagger in args.taggers:
            args.tagger = tagger
            tune = self.windows(args, args.tune_set)[::-1]
            test = self.windows(args, args.eval_set)[::-1]
            results[tagger] = alert_benchmark(tune, test, args.budgets)
        out = Path(args.out_dir or f"results/context_alerts_w{args.window_seconds:g}s_h{self.hop(args):g}s")
        out.mkdir(parents=True, exist_ok=True)
        (out / "alerts.json").write_text(json.dumps(results, indent=2))
        text = alert_section(results, args.tune_set, args.eval_set)
        (out / "report.md").write_text(f"Command: `rsed {' '.join(sys.argv[1:])}`\n\n" + text + "\n")
        print(text)
        print(f"\nwrote {out}/report.md, alerts.json")


@command
class ContextVocabNormality(_ContextCommand):
    path = ("context", "vocab-normality")
    help = "how normal each FSD50K class is in a scene (which classes may be labelled anomalous)"

    def add_arguments(self, p):
        super().add_arguments(p)
        p.add_argument("--ground-truth", default="data/fsd50k/FSD50K.ground_truth",
                       help="folder with vocabulary.csv (and dev.csv / eval.csv for clip counts)")
        p.add_argument("--scene", default="home")
        p.add_argument("--from", dest="sources", nargs="+", default=["asc2016-dev"], choices=list(ASC_SETS),
                       help="asc2016-eval holds the TUT Rare evaltest backgrounds: leave it out when that set "
                            "evaluates a head trained with these labels")
        p.add_argument("--normal-share", type=float, default=0.01)

    def run(self, args):
        from ..context.vocab import (label_counts_and_ancestors, read_vocabulary, vocab_normality, vocab_section,
                                     write_rows)
        self.guard(args)
        mat = self.build_matrix(args, args.sources)
        root = Path(args.ground_truth)
        counts, ancestors = label_counts_and_ancestors(root)
        rows = vocab_normality(mat, args.scene, read_vocabulary(root / "vocabulary.csv"), counts, ancestors,
                               args.normal_share)
        out = Path(args.out_dir or f"results/fsd50k_{args.scene.replace('/', '_')}_normality_{args.tagger}")
        out.mkdir(parents=True, exist_ok=True)
        write_rows(rows, out / "classes.csv")
        meta = mat.meta | {"threshold": mat.threshold}
        (out / "report.md").write_text(vocab_section(rows, args.scene, meta, args.normal_share))
        print(vocab_section(rows, args.scene, meta, args.normal_share))
        print(f"wrote {out}/classes.csv, report.md")


@command
class ContextRareEval(_ContextCommand):
    path = ("context", "rare-eval")
    help = "AUC of contextual-rarity scores on TUT Rare 2017 (matrix built without the test backgrounds)"

    def add_arguments(self, p):
        super().add_arguments(p)
        p.add_argument("--eval-set", default="rare-evaltest", choices=list(RARE_SETS))
        p.add_argument("--from", dest="sources", nargs="+", default=["asc2016-dev"], choices=list(ASC_SETS))
        _tune_args(p)

    def run(self, args):
        self.guard(args)
        self.run_rare_eval(args)


@command
class ContextAll(_ContextCommand):
    path = ("context", "all")
    help = "everything: extract -> matrix -> ASC CV -> quality checks -> TUT Rare evaluation -> report.md"

    def add_arguments(self, p):
        super().add_arguments(p)
        p.add_argument("--eval-set", default="rare-evaltest", choices=list(RARE_SETS))
        p.add_argument("--from", dest="sources", nargs="+", default=["asc2016-dev"], choices=list(ASC_SETS))
        _tune_args(p)
        _quality_args(p)

    def run(self, args):
        from ..context.report import asc_section, matrix_section, quality_section, rare_section
        from ..labels import audioset_names
        self.guard(args)
        for name in [*args.sources, args.eval_set]:
            self.windows(args, name)  # extract everything first (cached)
        mat, res = self.run_rare_eval(args)  # matrix without the evaluation backgrounds
        out = self.save_matrix(args, mat)
        sections = [f"# Contextual anomaly: scene-event matrix ({args.tagger}, {args.window_seconds:g} s windows)",
                    "", f"Command: `rsed {' '.join(sys.argv[1:])}`", "", matrix_section(mat, audioset_names())]
        if "asc2016-dev" in args.sources:
            sections += ["", asc_section(self.run_asc_cv(args))]
            sections += ["", *(quality_section(r, audioset_names(), t) + "\n" for t, r in self.run_quality(args))]
        sections += ["", rare_section(res, RARE_SETS[args.eval_set], audioset_names())]
        (out / "report.md").write_text("\n".join(sections) + "\n")
        print(f"\nwrote {out}/report.md, matrix.npz, matrix_*.csv, asc_cv.json, quality.json, {args.eval_set}.json")
