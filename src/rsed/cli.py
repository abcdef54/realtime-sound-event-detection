"""Command-line interface: `rsed <command> ...` (or `python -m rsed ...`)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np


def _add_model_args(p: argparse.ArgumentParser) -> None:
    from .config import DEFAULT_MODEL, MODEL_SPECS
    p.add_argument("--model", default=DEFAULT_MODEL, choices=list(MODEL_SPECS), help="pretrained model")
    p.add_argument("--device", default="auto", help="auto | cpu | cuda | cuda:N")
    p.add_argument("--precision", default="fp32", choices=["fp32", "fp16"],
                   help="fp32 (default, device-independent) or fp16 = CUDA autocast as in the official "
                        "EfficientAT inference (CUDA only)")
    p.add_argument("--checkpoint-dir", default=None, help="default: $RSED_CHECKPOINT_DIR or ./checkpoints")


def _add_extract_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--batch-size", type=int, default=32)
    p.add_argument("--workers", type=int, default=2, help="DataLoader workers for audio decoding")
    p.add_argument("--overwrite", action="store_true", help="recompute even if the cache exists")
    p.add_argument("--no-progress", action="store_true")


def _load_model(args):
    from .models import EfficientATExtractor
    model = EfficientATExtractor.from_pretrained(args.model, device=args.device,
                                                 checkpoint_dir=args.checkpoint_dir, precision=args.precision)
    print(f"Loaded {model.spec.name} ({model.spec.checkpoint_file}) on {model.device}, "
          f"precision={'fp16-autocast' if model._use_fp16() else 'fp32'}, embedding_dim={model.embedding_dim}",
          file=sys.stderr)
    return model


# --------------------------------------------------------------------------- commands
def cmd_models(args) -> None:
    from .config import MODEL_SPECS
    for s in MODEL_SPECS.values():
        print(f"{s.name:6s} width={s.width_mult:<4} AudioSet mAP={s.audioset_map:.3f} "
              f"emb_dim={s.embedding_dim:<4} {s.checkpoint_file}  (HEAR config {s.hear_config_name})")


def cmd_download_model(args) -> None:
    from .checkpoints import ensure_checkpoint
    from .config import get_spec
    print(ensure_checkpoint(get_spec(args.model), args.checkpoint_dir))


def cmd_infer(args) -> None:
    import torch
    from .audio import find_audio_files, load_audio
    from .labels import audioset_names
    model = _load_model(args)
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


def cmd_embed(args) -> None:
    from .audio import find_audio_files
    from .embeddings import AudioItem, extract_cached
    files = [f for inp in args.inputs for f in find_audio_files(inp)]
    if not files:
        sys.exit("no audio files found")
    label_names: list[str] = []
    items = []
    if args.labels_from_dirs:
        label_names = sorted({f.parent.name for f in files})
        lut = {n: i for i, n in enumerate(label_names)}
        items = [AudioItem(f, label=lut[f.parent.name], key=str(f)) for f in files]
    else:
        items = [AudioItem(f, key=str(f)) for f in files]
    model = _load_model(args)
    if args.clip_seconds is None and args.batch_size != 1:
        print("note: --clip-seconds not set -> variable lengths, using batch size 1 "
              "(clips > 10 s are embedded as the mean over 10 s windows, as in EfficientAT_HEAR)", file=sys.stderr)
    table = extract_cached(model, items, args.out, overwrite=args.overwrite, batch_size=args.batch_size,
                           num_workers=args.workers, clip_seconds=args.clip_seconds, label_names=label_names,
                           progress=not args.no_progress)
    print(f"embeddings {table.embeddings.shape}, logits {table.logits.shape} -> {args.out}")


def _esc50_items(args):
    from .datasets import esc50
    clips = esc50.select(esc50.load_meta(args.root), folds=args.folds, per_class=args.per_class)
    return esc50.to_items(clips, args.root), esc50.class_names(esc50.load_meta(args.root))


def _esc50_default_cache(args) -> Path:
    folds = "".join(map(str, sorted(args.folds or [1, 2, 3, 4, 5])))
    pc = f"_pc{args.per_class}" if args.per_class else ""
    return Path("cache") / f"esc50_{args.model}_f{folds}{pc}.npz"


def cmd_esc50_download(args) -> None:
    from .datasets import esc50
    esc50.download(args.root, keep_zip=args.keep_zip)


def cmd_esc50_embed(args):
    from .datasets import esc50
    from .embeddings import extract_cached
    items, names = _esc50_items(args)
    out = Path(args.out) if args.out else _esc50_default_cache(args)
    model = _load_model(args)
    table = extract_cached(model, items, out, overwrite=args.overwrite, batch_size=args.batch_size,
                           num_workers=args.workers, clip_seconds=esc50.CLIP_SECONDS, label_names=names,
                           progress=not args.no_progress, extra_meta={"dataset": "ESC-50"})
    print(f"ESC-50: {len(table)} clips, embeddings {table.embeddings.shape} -> {out}")
    return table


def cmd_esc50_eval(args) -> None:
    from .embeddings import EmbeddingTable
    from .evaluation import evaluate, format_report, write_report
    if args.cache and Path(args.cache).exists() and not args.overwrite:
        # Evaluate an existing cache (possibly a superset, e.g. all folds): it must come from the
        # requested model/precision and contain every requested clip; then restrict to those clips.
        table = EmbeddingTable.load(args.cache)
        want_prec = "fp16-autocast" if args.precision == "fp16" else "fp32"
        if table.meta.get("model") != args.model or table.meta.get("precision") != want_prec:
            sys.exit(f"cache {args.cache} was built with model={table.meta.get('model')} "
                     f"precision={table.meta.get('precision')}, but --model {args.model} "
                     f"--precision {args.precision} was requested (use --overwrite to rebuild)")
        items, _ = _esc50_items(args)
        wanted = [it.key for it in items]
        pos = {k: i for i, k in enumerate(table.keys.tolist())}
        missing = [k for k in wanted if k not in pos]
        if missing:
            sys.exit(f"cache {args.cache} lacks {len(missing)} requested clips (e.g. {missing[0]}); "
                     "use --overwrite to rebuild it for this selection")
        sel = np.zeros(len(table), dtype=bool)
        sel[[pos[k] for k in wanted]] = True
        table = table.subset(sel)
        print(f"Using cached logits from {args.cache} ({len(table)} clips selected)", file=sys.stderr)
    else:
        if args.cache:
            args.out = args.cache
        table = cmd_esc50_embed(args)
    res = evaluate(table.logits, table.labels, table.folds, table.label_names)
    print(format_report(res))
    out_dir = Path(args.out_dir) if args.out_dir else Path("results") / Path(
        args.cache or _esc50_default_cache(args)).stem
    js, cs = write_report(res, out_dir, extra={"cache_meta": table.meta})
    print(f"\nwrote {js}\nwrote {cs}")


def cmd_esc50_mapping(args) -> None:
    from .evaluation.esc50_mapping import ESC50_TO_AUDIOSET, validate_mapping
    validate_mapping()
    for m in ESC50_TO_AUDIOSET:
        labels = ", ".join(f"{n} [{i}]" for i, n in m.audioset) or "-"
        print(f"{m.esc50:<18} {m.tier:<12} {labels}")
        if args.verbose:
            if m.note:
                print(f"{'':31}note: {m.note}")
            for n, why in m.rejected:
                print(f"{'':31}rejected '{n}': {why}")


def cmd_aob_mapping(args) -> None:
    from .datasets import aob
    from .evaluation.aob_mapping import AOB_TO_AUDIOSET
    from .evaluation.esc50_mapping import validate_mapping
    validate_mapping(list(aob.CLASSES), AOB_TO_AUDIOSET)
    for m in AOB_TO_AUDIOSET:
        print(f"{m.esc50:<18} {m.tier:<9} " + (", ".join(f"{n} [{i}]" for i, n in m.audioset)))
        if args.verbose:
            if m.note:
                print(f"{'':28}note: {m.note}")
            for n, why in m.rejected:
                print(f"{'':28}rejected '{n}': {why}")


def cmd_aob_eval(args) -> None:
    from .datasets import aob
    from .embeddings import extract_cached
    from .evaluation import evaluate, write_report
    from .evaluation.aob_mapping import AOB_TO_AUDIOSET, HAZARD_CLASSES
    from .memguard import start_memory_guard
    start_memory_guard(args.max_rss_mb)
    names = list(aob.CLASSES)
    clips = aob.load_clips(args.root, args.split)
    info = aob.clip_info(clips)
    model = _load_model(args)
    items = aob.to_items(clips)
    if args.window_seconds:
        # sliding windows inside the padded clip, max over windows (no cache: cheap to recompute)
        from .embeddings import EmbeddingTable, extract_windowed_logits
        logits = extract_windowed_logits(model, items, clip_seconds=args.clip_seconds,
                                         window_seconds=args.window_seconds, batch_size=args.batch_size,
                                         num_workers=args.workers, progress=not args.no_progress)
        z = np.zeros((len(items), 0), np.float32)
        table = EmbeddingTable(z, logits, z, np.array([c.key for c in clips]),
                               np.array([it.label for it in items]), np.array([it.fold for it in items]), names,
                               {"model": args.model, "window_seconds": args.window_seconds,
                                "clip_seconds": args.clip_seconds, "aggregation": "max over windows"})
    else:
        cache = Path(args.cache or f"cache/aob_{args.model}_{args.split}_c{args.clip_seconds:g}s.npz")
        table = extract_cached(model, items, cache, overwrite=args.overwrite, batch_size=args.batch_size,
                               num_workers=args.workers, clip_seconds=args.clip_seconds, label_names=names,
                               progress=not args.no_progress,
                               extra_meta={"dataset": "Dataset-AOB", "split": args.split})
    keys = [c.key for c in clips]
    assert table.keys.tolist() == keys, "cache order does not match clip list"

    def run(mask=None):
        m = np.ones(len(clips), bool) if mask is None else mask
        return evaluate(table.logits[m], table.labels[m], table.folds[m], names, mapping=AOB_TO_AUDIOSET)

    res = run()
    dur = np.array([i["duration"] for i in info])
    sr = np.array([i["sample_rate"] for i in info])
    subsets = {"orig_duration<1s": dur < 1.0, "orig_duration>=1s": dur >= 1.0,
               "orig_sr<=16kHz": sr <= 16000, "orig_sr>16kHz": sr > 16000}
    if args.split == "all":
        subsets |= {f"split={s}": table.folds == i for s, i in aob.SPLIT_ID.items()}
    breakdown = {}
    for k, m in subsets.items():
        if m.sum() == 0:
            continue
        a = run(m)["aggregate"]["all_supported"]
        breakdown[k] = {"n_clips": int(m.sum()), "mAP": a["mAP"], "top1_acc": a["top1_acc"],
                        "macro_f1": a["macro_f1"]}
    res["breakdown"] = breakdown

    fmt = lambda x: "  -  " if x is None else f"{x:.3f}"
    win_txt = f", windows {args.window_seconds:g} s (~50% overlap, max over windows)" if args.window_seconds else ""
    print(f"\nDataset-AOB split={args.split}  model={args.model}  clips={len(clips)}  "
          f"input={args.clip_seconds:g} s (zero-pad / truncate){win_txt}")
    print(f"{'class':<18}{'tier':<9}{'n':>5}{'AP':>8}{'P':>8}{'R':>8}{'F1':>8}")
    for r in sorted(res["per_class"], key=lambda r: -(r["ap"] or 0)):
        star = " *" if r["class"] in HAZARD_CLASSES else ""
        print(f"{r['class']:<18}{r['tier']:<9}{r['n_clips']:>5}{fmt(r['ap']):>8}{fmt(r['precision']):>8}"
              f"{fmt(r['recall']):>8}{fmt(r['f1']):>8}{star}")
    a = res["aggregate"]["all_supported"]
    print(f"mAP={fmt(a['mAP'])}  top-1 acc={fmt(a['top1_acc'])}  macro-F1={fmt(a['macro_f1'])}   (* = hazard class)")
    cm = res["confusion"]
    short = [n[:6] for n in cm["labels"]]
    print("\nconfusion (rows = true, cols = predicted):\n" + " " * 18 + "".join(f"{s:>7}" for s in short))
    for lab, row in zip(cm["labels"], cm["matrix"]):
        print(f"{lab:<18}" + "".join(f"{v:>7}" for v in row))
    print("\nbreakdown:")
    for k, v in breakdown.items():
        print(f"  {k:<20} n={v['n_clips']:>5}  mAP={fmt(v['mAP'])}  top-1={fmt(v['top1_acc'])}")
    wtag = f"_w{args.window_seconds:g}s" if args.window_seconds else ""
    out_dir = Path(args.out_dir or f"results/aob_{args.model}_{args.split}{wtag}")
    js, cs = write_report(res, out_dir, extra={"cache_meta": table.meta}, name="aob_audioset_head")
    print(f"\nwrote {js}\nwrote {cs}")


def _dcase_windowed_table(args, machine_type, clips, secs):
    """Device-style embeddings: 2 s (etc.) windows, mean over windows, fp32 torch or int8 LiteRT."""
    from .datasets import dcase2020t2 as dc
    from .embeddings import EmbeddingTable
    bk = "int8" if args.backend == "litert" else "fp32"
    cache = Path(args.cache_dir) / f"dcase_{args.model}_w{args.window_seconds:g}s_{bk}_{machine_type}.npz"
    if cache.exists() and not getattr(args, "overwrite", False):
        table = EmbeddingTable.load(cache)
        if table.keys.tolist() != [c.key for c in clips]:
            raise SystemExit(f"{cache} does not match the clip list; delete it to rebuild")
        return table
    from .anomaly.windowed import windowed_clip_embeddings
    if getattr(args, "_model_obj", None) is None:
        args._model_obj = _load_model(args)
    runner = None
    if args.backend == "litert":
        from .runtime.litert import LiteRTRunner
        path = args.tflite or f"exports/{args.model}_w{args.window_seconds:g}s_backbone_int8.tflite"
        runner = LiteRTRunner(path, num_threads=args.threads)
    table = windowed_clip_embeddings(args._model_obj, dc.to_items(clips), clip_seconds=secs,
                                     window_seconds=args.window_seconds, backend=args.backend, runner=runner,
                                     batch_size=args.batch_size, num_workers=args.workers,
                                     progress=not args.no_progress, label_names=["normal", "anomaly"],
                                     extra_meta={"dataset": "DCASE2020-T2-dev", "machine_type": machine_type})
    table.save(cache)
    print(f"saved {cache}" + (f"  (input clipped {table.meta['input_clipped_frac']:.4%}, outputs saturated "
                              f"{table.meta['output_saturated_frac']:.4%})" if runner else ""))
    return table


def _dcase_table(args, machine_type):
    from .datasets import dcase2020t2 as dc
    from .embeddings import extract_cached
    clips = dc.load_clips(args.root, machine_type)
    secs = dc.native_seconds(clips)
    if getattr(args, "window_seconds", None):
        table = _dcase_windowed_table(args, machine_type, clips, secs)
        if table.meta.get("load_errors"):
            raise SystemExit(f"files failed to load for {machine_type}; refusing to build a bank from silence")
        return clips, table
    cache = Path(args.cache_dir) / f"dcase_{args.model}_{machine_type}.npz"
    model = args._model_obj if getattr(args, "_model_obj", None) else None
    if model is None and not cache.exists():
        args._model_obj = model = _load_model(args)
    if model is None:  # cache exists; validate against the clip list without loading the network
        from .embeddings import EmbeddingTable
        table = EmbeddingTable.load(cache)
        if table.keys.tolist() != [c.key for c in clips] or table.meta.get("model") != args.model:
            raise SystemExit(f"{cache} does not match the current clip list / model; delete it to rebuild")
    else:
        table = extract_cached(model, dc.to_items(clips), cache, overwrite=getattr(args, "overwrite", False),
                               batch_size=args.batch_size, num_workers=args.workers, clip_seconds=secs,
                               label_names=["normal", "anomaly"], progress=not args.no_progress,
                               extra_meta={"dataset": "DCASE2020-T2-dev", "machine_type": machine_type})
    if table.meta.get("load_errors"):
        raise SystemExit(f"{len(table.meta['load_errors'])} files failed to load for {machine_type}; "
                         "refusing to build a normal bank from silence")
    return clips, table


def cmd_dcase_extract(args) -> None:
    from .datasets import dcase2020t2 as dc
    from .memguard import start_memory_guard
    start_memory_guard(args.max_rss_mb)
    for t in args.types or dc.MACHINE_TYPES:
        clips, table = _dcase_table(args, t)
        print(f"{t}: {len(clips)} clips -> embeddings {table.embeddings.shape}, clf1 {table.clf1.shape}")


DCASE_FEATURES = ("hear", "blocks", "mel", "clf1", "hear+clf1")


def _dcase_features(table, name):
    e = table.embeddings
    return {"hear": e, "mel": e[:, :128], "blocks": e[:, 128:], "clf1": table.clf1,
            "hear+clf1": np.concatenate([e, table.clf1], axis=1)}[name]


def cmd_dcase_eval(args) -> None:
    import itertools
    import json
    from .anomaly import NormalBank, detection_metrics
    from .datasets import dcase2020t2 as dc
    from .memguard import start_memory_guard
    start_memory_guard(args.max_rss_mb)
    types = args.types or list(dc.MACHINE_TYPES)
    data = {t: _dcase_table(args, t) for t in types}
    grid = list(itertools.product(args.features, args.norm, args.k, args.scope))
    wtag = (f"_w{args.window_seconds:g}s_{'int8' if args.backend == 'litert' else 'fp32'}"
            if getattr(args, "window_seconds", None) else "")
    out_dir = Path(args.out_dir or f"results/dcase_knn_{args.model}{wtag}")
    rows, summary = [], []
    for ci, (feat, norm, k, scope) in enumerate(grid):
        per_type = {}
        global_bank = None
        if scope == "all":  # one shared bank: train normals of every machine type and ID
            xs = [_dcase_features(tb, feat)[np.array([c.split == "train" for c in cl])] for cl, tb in data.values()]
            global_bank = NormalBank(k=k, normalization=norm,
                                     threshold_percentile=args.threshold_percentile).fit(np.concatenate(xs))
        for t, (clips, table) in data.items():
            x = _dcase_features(table, feat)
            split = np.array([c.split for c in clips])
            ids = np.array([c.machine_id for c in clips])
            y = table.labels
            id_res = {}
            type_bank = global_bank
            if scope == "type":
                type_bank = NormalBank(k=k, normalization=norm, threshold_percentile=args.threshold_percentile)
                type_bank.fit(x[split == "train"])
            for mid in sorted(set(ids)):
                tr, te = (split == "train") & (ids == mid), (split == "test") & (ids == mid)
                bank = type_bank or NormalBank(k=k, normalization=norm,
                                               threshold_percentile=args.threshold_percentile).fit(x[tr])
                m = detection_metrics(y[te], bank.score(x[te]), bank.threshold)
                m |= {"bank_size": int(len(bank.bank)), "n_floored_dims": bank.normalizer.n_floored}
                id_res[mid] = m
                rows.append({"features": feat, "norm": norm, "k": k, "scope": scope, "machine_type": t,
                             "machine_id": mid, **{kk: m[kk] for kk in ("auc", "pauc", "precision", "recall", "f1",
                                                                       "false_alarm_rate", "n", "n_anomaly",
                                                                       "bank_size")}})
                if ci == 0 and args.save_banks:
                    bank.meta |= {"model": args.model, "features": feat, "machine_type": t, "machine_id": mid,
                                  "scope": scope}
                    bank.save(out_dir / "normal_banks" / f"{t}_id{mid}.npz")
            per_type[t] = {"auc": float(np.mean([r["auc"] for r in id_res.values()])),
                           "pauc": float(np.mean([r["pauc"] for r in id_res.values()])),
                           "f1": float(np.mean([r["f1"] for r in id_res.values()])), "ids": id_res}
        avg = {kk: float(np.mean([v[kk] for v in per_type.values()])) for kk in ("auc", "pauc", "f1")}
        summary.append({"features": feat, "norm": norm, "k": k, "scope": scope, "mean": avg,
                        "per_type": {t: {kk: v[kk] for kk in ("auc", "pauc", "f1")} for t, v in per_type.items()}})
        if ci == 0:
            primary = per_type
    # ---- print: primary config in detail, then the whole grid
    f0, n0, k0, s0 = grid[0]
    print(f"\nDCASE 2020 T2 dev | model={args.model}{wtag or ' (10 s clip, fp32)'} | features={f0} norm={n0} k={k0} bank={s0} | "
          f"threshold = P{args.threshold_percentile:g} of leave-one-out bank scores")
    print(f"{'machine':<12}{'id':>4}{'AUC':>8}{'pAUC':>8}{'prec':>7}{'rec':>7}{'F1':>7}{'FAR':>7}{'bank':>6}")
    for t, v in primary.items():
        for mid, m in v["ids"].items():
            print(f"{t:<12}{mid:>4}{m['auc']:8.3f}{m['pauc']:8.3f}{m['precision']:7.2f}{m['recall']:7.2f}"
                  f"{m['f1']:7.2f}{m['false_alarm_rate']:7.2f}{m['bank_size']:6d}")
        print(f"{t + ' (mean)':<16}{v['auc']:8.3f}{v['pauc']:8.3f}{'':14}{v['f1']:7.2f}")
    if len(grid) > 1:
        print("\nconfig sweep (mean over machine types; AUC / pAUC):")
        print(f"{'features':<10}{'norm':<11}{'k':>3} {'bank':<5}{'AUC':>7}{'pAUC':>7}  " +
              " ".join(f"{t[:8]:>13}" for t in types))
        for s in sorted(summary, key=lambda s: -s["mean"]["auc"]):
            print(f"{s['features']:<10}{s['norm']:<11}{s['k']:>3} {s['scope']:<5}{s['mean']['auc']:7.3f}"
                  f"{s['mean']['pauc']:7.3f}  " + " ".join(f"{v['auc']:.3f}/{v['pauc']:.3f}".rjust(13)
                                                         for v in s["per_type"].values()))
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "summary.json").write_text(json.dumps({"model": args.model, "grid_order": "first = primary",
                                                      "configs": summary}, indent=2))
    import csv as _csv
    with open(out_dir / "per_id.csv", "w", newline="") as f:
        w = _csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"\nwrote {out_dir / 'summary.json'}, {out_dir / 'per_id.csv'}"
          + (f", normal banks in {out_dir / 'normal_banks'}" if args.save_banks else ""))


# --------------------------------------------------------------------------- parser
def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="rsed", description="EfficientAT (HEAR) embeddings, AudioSet tagging, "
                                                          "ESC-50 evaluation")
    sub = ap.add_subparsers(dest="command", required=True)

    p = sub.add_parser("models", help="list supported pretrained models")
    p.set_defaults(func=cmd_models)

    p = sub.add_parser("download-model", help="download + verify a checkpoint")
    _add_model_args(p)
    p.set_defaults(func=cmd_download_model)

    p = sub.add_parser("infer", help="AudioSet tagging (top-k labels) for files / directories")
    p.add_argument("inputs", nargs="+")
    _add_model_args(p)
    p.add_argument("--top-k", type=int, default=10)
    p.add_argument("--json", action="store_true")
    p.add_argument("--save-embeddings", metavar="DIR", help="also save each clip embedding as DIR/<stem>.npy")
    p.set_defaults(func=cmd_infer)

    p = sub.add_parser("embed", help="extract HEAR embeddings + logits for files / directories into .npz")
    p.add_argument("inputs", nargs="+")
    p.add_argument("--out", required=True, help="output .npz (also used as cache)")
    p.add_argument("--clip-seconds", type=float, default=None,
                   help="pad/truncate every clip to this length (enables batching)")
    p.add_argument("--labels-from-dirs", action="store_true", help="label = name of the parent directory")
    _add_model_args(p)
    _add_extract_args(p)
    p.set_defaults(func=cmd_embed)

    esc = sub.add_parser("esc50", help="ESC-50 dataset commands").add_subparsers(dest="esc50_cmd", required=True)
    p = esc.add_parser("download", help="download + extract ESC-50 (~650 MB)")
    p.add_argument("--root", default="data")
    p.add_argument("--keep-zip", action="store_true")
    p.set_defaults(func=cmd_esc50_download)

    p = esc.add_parser("mapping", help="print the AudioSet -> ESC-50 label mapping")
    p.add_argument("-v", "--verbose", action="store_true", help="show notes and rejected candidates")
    p.set_defaults(func=cmd_esc50_mapping)

    for name, func, hlp in [("embed", cmd_esc50_embed, "extract ESC-50 embeddings + logits to .npz"),
                            ("eval", cmd_esc50_eval, "evaluate the pretrained AudioSet head on ESC-50")]:
        p = esc.add_parser(name, help=hlp)
        p.add_argument("--root", default="data")
        p.add_argument("--folds", type=int, nargs="+", default=None, help="official folds to use (default all)")
        p.add_argument("--per-class", type=int, default=None, help="subset: first N clips per class per fold")
        _add_model_args(p)
        _add_extract_args(p)
        if name == "embed":
            p.add_argument("--out", default=None, help="default: cache/esc50_<model>_f<folds>[_pcN].npz")
        else:
            p.add_argument("--cache", default=None, help="reuse/create this embedding cache (.npz)")
            p.add_argument("--out-dir", default=None, help="default: results/<cache name>")
            p.set_defaults(out=None)
        p.set_defaults(func=func)
    dcp = sub.add_parser("dcase", help="DCASE 2020 Task 2 anomaly detection (kNN on embeddings)").add_subparsers(
        dest="dcase_cmd", required=True)
    for name, func, hlp in [("extract", cmd_dcase_extract, "extract + cache embeddings per machine type"),
                            ("eval", cmd_dcase_eval, "kNN normal-bank anomaly detection, AUC/pAUC per machine ID")]:
        p = dcp.add_parser(name, help=hlp)
        p.add_argument("--root", default="data/dcase2020_task2")
        p.add_argument("--types", nargs="+", default=None, help="machine types (default: all six)")
        p.add_argument("--cache-dir", default="cache")
        p.add_argument("--max-rss-mb", type=float, default=2500)
        p.add_argument("--window-seconds", type=float, default=None,
                       help="device-style embeddings: windows of this length (~50%% overlap), mean over windows")
        p.add_argument("--backend", default="torch", choices=["torch", "litert"],
                       help="with --window-seconds: torch = fp32 PyTorch, litert = exported int8 TFLite model")
        p.add_argument("--tflite", default=None, help="int8 model (default exports/<model>_w<W>s_backbone_int8.tflite)")
        p.add_argument("--threads", type=int, default=4, help="LiteRT threads")
        _add_model_args(p)
        _add_extract_args(p)
        if name == "eval":
            p.add_argument("--features", nargs="+", default=["hear"], choices=list(DCASE_FEATURES))
            p.add_argument("--norm", nargs="+", default=["zscore_l2"], choices=["none", "zscore", "zscore_l2"])
            p.add_argument("--k", nargs="+", type=int, default=[5])
            p.add_argument("--scope", nargs="+", default=["id"], choices=["id", "type", "all"],
                           help="one normal bank per machine ID (default), per machine type, or one shared bank")
            p.add_argument("--threshold-percentile", type=float, default=90.0)
            p.add_argument("--save-banks", action="store_true", help="save the first config's normal banks (.npz)")
            p.add_argument("--out-dir", default=None)
        p.set_defaults(func=func)

    aobp = sub.add_parser("aob", help="Dataset-AOB commands").add_subparsers(dest="aob_cmd", required=True)
    p = aobp.add_parser("mapping", help="print the AudioSet -> AOB label mapping")
    p.add_argument("-v", "--verbose", action="store_true")
    p.set_defaults(func=cmd_aob_mapping)
    p = aobp.add_parser("eval", help="zero-shot evaluation of the AudioSet head on Dataset-AOB")
    p.add_argument("--root", default="data/aob")
    p.add_argument("--split", default="dev", choices=["dev", "eval", "all"])
    p.add_argument("--clip-seconds", type=float, default=4.0, help="pad/truncate every clip to this length")
    p.add_argument("--window-seconds", type=float, default=None,
                   help="sliding windows of this length inside the clip (~50%% overlap), max over windows")
    p.add_argument("--cache", default=None)
    p.add_argument("--out-dir", default=None)
    p.add_argument("--max-rss-mb", type=float, default=2500)
    _add_model_args(p)
    _add_extract_args(p)
    p.set_defaults(func=cmd_aob_eval)
    return ap


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
