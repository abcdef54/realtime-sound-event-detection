"""Export EfficientAT backbones to int8 TFLite and measure what quantization costs.

    .venv-export/bin/python -m rsed.export --models mn01 mn02 mn04 --window-seconds 1.0

For every model this writes two files to --out-dir:
  <model>_w<window>_backbone_int8.tflite   deployment model: mel -> block_emb (+ pooled), no AudioSet head
  <model>_w<window>_audioset_int8.tflite   same + original AudioSet head; used to measure task accuracy
and a report (JSON + Markdown) to --report-dir comparing PyTorch fp32 vs TFLite float32 vs TFLite int8:
  * fidelity on held-out windows (cosine similarity of embeddings, logit / probability error,
    AudioSet top-1 agreement);
  * ESC-50 zero-shot task metrics with streaming windows (max over windows per clip), fp32 vs int8;
  * TFLite Micro check: model loads/runs in the TFLM runtime, minimum tensor-arena size, and
    agreement with the TFLite int8 interpreter.
Calibration (--calib-source):
  esc50    windows from ESC-50 folds != --eval-fold (the original exports). ESC-50 clips are also hazard
           test events, so these models' quantisation ranges have seen test audio.
  neutral  CochlScene Train backgrounds + FSD50K dev events mixed in (see export/calibration.py); none of it
           is in any evaluation set. Needs the CochlScene volumes (--cochlscene-root, e.g. the USB drive).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import torch

from ..audio import load_audio, pad_or_truncate
from ..datasets import esc50
from ..evaluation import evaluate
from ..memguard import start_memory_guard
from ..models import EfficientATExtractor

HAZARD = ["glass_breaking", "siren", "crying_baby", "clock_alarm", "fireworks", "door_wood_knock", "coughing"]


def sig(x):
    return 1.0 / (1.0 + np.exp(-x.astype(np.float64)))


@torch.inference_mode()
def mel_windows(model: EfficientATExtractor, wavs: np.ndarray, win: int, hop: int,
                clips_per_chunk: int = 32) -> np.ndarray:
    """(N, n_samples) -> (N, n_windows, n_mels, n_frames) using the exact PyTorch front-end.

    Processed in chunks of clips: `unfold` with hop < win is an overlapping view, so reshaping it
    copies; doing that for the whole dataset at once used several GB (crashed WSL)."""
    n_win = (wavs.shape[1] - win) // hop + 1  # windows fully inside the clip
    n_frames = model.frontend.num_frames(win)
    out = np.empty((len(wavs), n_win, model.spec.frontend.n_mels, n_frames), dtype=np.float32)
    for c0 in range(0, len(wavs), clips_per_chunk):
        chunk = torch.from_numpy(wavs[c0:c0 + clips_per_chunk]).unfold(1, win, hop)
        n = chunk.shape[0]
        out[c0:c0 + n] = model.frontend(chunk.reshape(n * n_win, win)).numpy().reshape(n, n_win, *out.shape[2:])
    return out


def with_block_emb(out: dict, collect) -> dict:
    """Host-side concat of the separate pooled block outputs (as the device would do)."""
    out["block_emb"] = np.concatenate([out[f"b{c}"] for c in collect], axis=1)
    return out


@torch.inference_mode()
def torch_outputs(model: EfficientATExtractor, mels: np.ndarray) -> dict[str, np.ndarray]:
    collect = model.net.collect_component_ids
    res = {f"b{c}": [] for c in collect} | {"pooled": [], "logits": []}
    for i in range(0, len(mels), 512):
        logits, feats = model.net(torch.from_numpy(mels[i:i + 512]).unsqueeze(1))
        for c, f in zip(collect, feats["block_features"]):
            res[f"b{c}"].append(f.numpy())
        res["pooled"].append(feats["classifier_features"][0].numpy())
        res["logits"].append(logits.numpy())
    return with_block_emb({k: np.concatenate(v) for k, v in res.items()}, collect)


def run_tflite(runner, mels: np.ndarray, collect) -> dict[str, np.ndarray]:
    outs = [runner(m) for m in mels]
    return with_block_emb({k: np.stack([o[k] for o in outs]) for k in outs[0]}, collect)


def cosine(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    return (a * b).sum(1) / (np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1) + 1e-12)


def fidelity(ref: dict, test: dict) -> dict:
    out = {}
    for k in ("block_emb", "pooled"):
        c = cosine(ref[k], test[k])
        rel = np.linalg.norm(ref[k] - test[k], axis=1) / (np.linalg.norm(ref[k], axis=1) + 1e-12)
        out[k] = {"cos_mean": float(c.mean()), "cos_min": float(c.min()), "rel_err_mean": float(rel.mean())}
    if "logits" in test:
        pr, pt = sig(ref["logits"]), sig(test["logits"])
        out["logits"] = {"max_abs": float(np.abs(ref["logits"] - test["logits"]).max()),
                         "prob_max_abs": float(np.abs(pr - pt).max()),
                         "prob_mean_abs": float(np.abs(pr - pt).mean()),
                         "top1_agreement": float((ref["logits"].argmax(1) == test["logits"].argmax(1)).mean())}
    return out


def clip_eval(logits_w: np.ndarray, n_clips: int, k: int, targets, folds, names) -> dict:
    p = sig(logits_w).reshape(n_clips, k, -1).max(axis=1).clip(1e-7, 1 - 1e-7)
    r = evaluate(np.log(p / (1 - p)), targets, folds, names)
    a = r["aggregate"]["all_supported"]
    pc = {row["class"]: row["ap"] for row in r["per_class"]}
    return {"mAP": a["mAP"], "top1_acc": a["top1_acc"], "top5_acc": a["top5_acc"], "macro_f1": a["macro_f1"],
            "hazard_ap": {c: pc[c] for c in HAZARD}, "per_class_ap": pc}


TFLM_PROBE = r"""
import sys, numpy as np
from tflite_micro import runtime
model = open(sys.argv[1], 'rb').read()
arena = int(sys.argv[2])
it = runtime.Interpreter.from_bytes(model, arena_size=arena)
if len(sys.argv) > 3:
    x = np.load(sys.argv[3])
    outs = []
    for w in x:
        it.set_input(w, 0)
        it.invoke()
        outs.append([it.get_output(i).copy() for i in range(int(sys.argv[5]))])
    np.savez(sys.argv[4], **{f"o{i}": np.stack([w[i] for w in outs]) for i in range(int(sys.argv[5]))})
print('OK')
"""


def tflm_check(model_path: Path, x_q: np.ndarray, n_out: int, work: Path) -> dict:
    """Load + run the model in the TFLite Micro runtime (reference kernels) in a subprocess (TFLM
    aborts the process on allocation failure). Returns the minimum arena size and the raw outputs
    (subgraph output order) for the quantized inputs `x_q`."""
    probe = work / "tflm_probe.py"
    probe.write_text(TFLM_PROBE)

    def ok(arena: int) -> bool:
        r = subprocess.run([sys.executable, str(probe), str(model_path), str(arena)], capture_output=True, text=True)
        return r.returncode == 0 and "OK" in r.stdout

    hi = 64 * 1024
    while not ok(hi):
        hi *= 2
        if hi > 64 * 1024 * 1024:
            return {"loads": False}
    lo = 1024
    while hi - lo > 1024:  # binary search the minimum arena with 1 KB resolution
        mid = (lo + hi) // 2
        lo, hi = (lo, mid) if ok(mid) else (mid, hi)
    xin, xout = work / "tflm_in.npy", work / "tflm_out.npz"
    np.save(xin, x_q)
    t0 = time.time()
    r = subprocess.run([sys.executable, str(probe), str(model_path), str(hi + 4096), str(xin), str(xout), str(n_out)],
                       capture_output=True, text=True)
    res = {"loads": True, "min_arena_bytes": hi}
    if r.returncode == 0:
        with np.load(xout) as z:
            res["outputs"] = [z[f"o{i}"] for i in range(n_out)]  # each (n_windows, 1, dim)
        res["pc_reference_kernel_ms_per_window"] = round((time.time() - t0) * 1000 / len(x_q), 1)
    else:
        res["run_error"] = r.stderr[-500:]
    return res


def main(argv=None):
    import tensorflow as tf
    from .tflite import TFLiteRunner, TFMobileNetV3, convert

    ap = argparse.ArgumentParser(prog="python -m rsed.export")
    ap.add_argument("--models", nargs="+", default=["mn01", "mn02", "mn04"])
    ap.add_argument("--window-seconds", type=float, default=1.0)
    ap.add_argument("--hop-seconds", type=float, default=0.5)
    ap.add_argument("--data-root", default="data")
    ap.add_argument("--eval-fold", type=int, default=1)
    ap.add_argument("--calib-windows", type=int, default=400)
    ap.add_argument("--calib-source", choices=["esc50", "neutral"], default="esc50")
    ap.add_argument("--calib-event-fraction", type=float, default=0.33,
                    help="neutral: share of calibration windows with an FSD50K dev event mixed in")
    ap.add_argument("--cochlscene-root", default="/mnt/e/datasets/cochlscene")
    ap.add_argument("--events-csv", default="results/hazards/events.csv",
                    help="neutral: hazard test events whose Freesound IDs are excluded from calibration")
    ap.add_argument("--out-dir", default="exports")
    ap.add_argument("--report-dir", default=None)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--tflm-windows", type=int, default=100, help="windows run through TFLite Micro")
    ap.add_argument("--quant", nargs="+", default=["int8", "int16x8"], choices=["int8", "int16x8"])
    ap.add_argument("--max-rss-mb", type=float, default=2500, help="hard memory cap for this process (0 = off)")
    args = ap.parse_args(argv)
    start_memory_guard(args.max_rss_mb)
    torch.set_num_threads(min(4, torch.get_num_threads()))

    sr = 32000
    win, hop = int(args.window_seconds * sr), int(args.hop_seconds * sr)
    tag = f"w{args.window_seconds:g}s"
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    report_dir = Path(args.report_dir or f"results/tflite_{tag}")
    report_dir.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(0)

    clips = esc50.load_meta(args.data_root)
    names = esc50.class_names(clips)
    audio_dir = esc50.dataset_dir(args.data_root) / "audio"
    load = lambda c: pad_or_truncate(load_audio(audio_dir / c.filename, sr), 5 * sr)
    eval_clips = [c for c in clips if c.fold == args.eval_fold]
    if args.calib_source == "esc50":
        calib_pool = [c for c in clips if c.fold != args.eval_fold]
        calib_clips = [calib_pool[i] for i in rng.choice(len(calib_pool), args.calib_windows, replace=False)]
        calib_wav = np.stack([load(c) for c in calib_clips])
        calib_desc = (f"{args.calib_windows} random {args.window_seconds:g}s windows from ESC-50 folds "
                      f"!= {args.eval_fold}")
    else:
        from .calibration import neutral_calibration_audio
        calib_wav, info = neutral_calibration_audio(
            args.calib_windows, args.window_seconds, args.cochlscene_root, Path(args.data_root) / "fsd50k",
            args.events_csv, event_fraction=args.calib_event_fraction)
        calib_desc = (f"{info['n_windows']} {args.window_seconds:g}s windows: {info['background']}; "
                      f"{info['event_windows']} with {info['events']}")
    print(f"loading audio: {len(eval_clips)} eval clips (fold {args.eval_fold}); calibration: {calib_desc}")
    eval_wav = np.stack([load(c) for c in eval_clips])
    targets = np.array([c.target for c in eval_clips])
    folds = np.array([c.fold for c in eval_clips])

    report = {"window_seconds": args.window_seconds, "hop_seconds": args.hop_seconds, "eval_fold": args.eval_fold,
              "calibration": calib_desc, "calib_source": args.calib_source, "tensorflow": tf.__version__, "torch": torch.__version__,
              "models": {}}
    # The mel front-end config is identical for all models -> compute windows once, then drop the audio.
    fe_model = EfficientATExtractor.from_pretrained(args.models[0], device="cpu")
    ev_all = mel_windows(fe_model, eval_wav, win, hop)
    n_clips, k, n_mels, n_frames = ev_all.shape
    ev_all = ev_all.reshape(n_clips * k, n_mels, n_frames)
    cal_all = mel_windows(fe_model, calib_wav, win, hop)
    cal_all = np.ascontiguousarray(cal_all[np.arange(len(cal_all)), rng.integers(0, cal_all.shape[1], len(cal_all))])
    del eval_wav, calib_wav, fe_model
    import gc
    gc.collect()

    for name in args.models:
        t0 = time.time()
        model = EfficientATExtractor.from_pretrained(name, device="cpu")
        assert model.spec.frontend == EfficientATExtractor.from_pretrained(args.models[0], device="cpu").spec.frontend
        ev, cal = ev_all, cal_all
        collect = model.net.collect_component_ids
        print(f"\n=== {name}: input (1,{n_mels},{n_frames},1), {n_clips}x{k} eval windows, {len(cal)} calib windows")

        tf_dep = TFMobileNetV3(model.net, with_audioset_head=False)
        tf_as = TFMobileNetV3(model.net, with_audioset_head=True)

        ref = torch_outputs(model, ev)
        # 1) TF graph (float) == PyTorch?
        sub = ev[:64]
        tfo = with_block_emb({kk: v.numpy() for kk, v in tf_as(tf.constant(sub[..., None])).items()}, collect)
        graph_err = {kk: float(np.abs(tfo[kk] - ref[kk][:64]).max()) for kk in ("block_emb", "pooled", "logits")}
        print("TF graph vs PyTorch max|diff|:", graph_err)

        n_fid = min(400, len(ev))
        r_f32 = TFLiteRunner(convert(tf_as, n_mels, n_frames, mode="float32"), args.threads)
        fid_f32 = fidelity({kk: v[:n_fid] for kk, v in ref.items()}, run_tflite(r_f32, ev[:n_fid], collect))
        task_fp32 = clip_eval(ref["logits"], n_clips, k, targets, folds, names)
        entry = {"input_shape": [1, n_mels, n_frames, 1], "tf_graph_vs_torch_max_abs": graph_err,
                 "fidelity_tflite_float32": fid_f32, "esc50_fp32_torch": task_fp32, "quant": {}}
        dep_f32 = convert(tf_dep, n_mels, n_frames, mode="float32")
        (out_dir / f"{name}_{tag}_backbone_float32.tflite").write_bytes(dep_f32)
        entry["backbone_float32_bytes"] = len(dep_f32)
        print(f"fp32: ESC-50 fold {args.eval_fold} mAP={task_fp32['mAP']:.3f} top1={task_fp32['top1_acc']:.3f}")

        for mode in args.quant:
            fuse = mode != "int16x8"
            dep_b = convert(TFMobileNetV3(model.net, False, fuse), n_mels, n_frames, cal, mode)
            as_b = convert(TFMobileNetV3(model.net, True, fuse), n_mels, n_frames, cal, mode)
            dep_path = out_dir / f"{name}_{tag}_backbone_{mode}.tflite"
            dep_path.write_bytes(dep_b)
            (out_dir / f"{name}_{tag}_audioset_{mode}.tflite").write_bytes(as_b)
            r_q = TFLiteRunner(as_b, args.threads)
            r_dep = TFLiteRunner(dep_b, args.threads)
            out_q = run_tflite(r_q, ev, collect)
            fid_q = fidelity(ref, out_q)
            task_q = clip_eval(out_q["logits"], n_clips, k, targets, folds, names)

            # TFLite Micro (the runtime used on the ESP32) on the deployment model: run real windows
            # through it and compare with TFLite and with PyTorch fp32.
            n_tflm = min(args.tflm_windows, len(ev))
            idx = np.linspace(0, len(ev) - 1, n_tflm).astype(int)
            xq = np.stack([r_dep.quantize_input(w) for w in ev[idx]])
            plain = tf.lite.Interpreter(model_content=dep_b, experimental_op_resolver_type=
                                        tf.lite.experimental.OpResolverType.BUILTIN_WITHOUT_DEFAULT_DELEGATES)
            plain.allocate_tensors()
            idx_to_name = {d["index"]: n for n, d in r_dep.outs.items()}
            out_names = [idx_to_name[d["index"]] for d in plain.get_output_details()]  # subgraph order
            tflm = tflm_check(dep_path, xq, len(out_names), report_dir)
            if "outputs" in tflm:
                deq = {}
                for n, y in zip(out_names, tflm.pop("outputs")):
                    sc, zp = r_dep.outs[n]["quantization"]
                    deq[n] = (y.astype(np.float32).reshape(len(y), -1) - zp) * sc
                micro = with_block_emb(deq, collect)
                lite = run_tflite(r_dep, ev[idx], collect)
                tflm["emb_cos_vs_tflite_mean"] = float(cosine(micro["block_emb"], lite["block_emb"]).mean())
                tflm["emb_cos_vs_tflite_min"] = float(cosine(micro["block_emb"], lite["block_emb"]).min())
                tflm["emb_cos_vs_torch_fp32_mean"] = float(cosine(micro["block_emb"], ref["block_emb"][idx]).mean())
                tflm["emb_cos_tflite_vs_torch_fp32_mean"] = float(cosine(lite["block_emb"], ref["block_emb"][idx]).mean())
                tflm["n_windows"] = n_tflm
            s_in, z_in = r_dep.inp["quantization"]
            entry["quant"][mode] = {
                "file": str(dep_path), "backbone_bytes": len(dep_b), "audioset_bytes": len(as_b),
                "io_dtype": r_dep.dtype_name(), "ops": r_dep.op_names(dep_b), "float_tensors": r_dep.float_tensors(),
                "input_quant": {"scale": float(s_in), "zero_point": int(z_in)},
                "outputs": {n: {"shape": d["shape"].tolist(), "scale": float(d["quantization"][0]),
                                "zero_point": int(d["quantization"][1])} for n, d in r_dep.outs.items()},
                "fidelity": fid_q, "esc50": task_q, "tflm": tflm,
            }
            print(f"{mode}: emb cos={fid_q['block_emb']['cos_mean']:.4f} (min {fid_q['block_emb']['cos_min']:.3f}) "
                  f"AS top1 agree={fid_q['logits']['top1_agreement']:.3f} | ESC-50 mAP={task_q['mAP']:.3f} "
                  f"top1={task_q['top1_acc']:.3f} | {len(dep_b)/1024:.0f} KB, TFLM {tflm} | ops {entry['quant'][mode]['ops']}")
        entry["seconds"] = round(time.time() - t0, 1)
        report["models"][name] = entry
        del r_q, r_dep, r_f32, plain, out_q, ref
        gc.collect()

    (report_dir / "report.json").write_text(json.dumps(report, indent=2))
    (report_dir / "report.md").write_text(markdown(report))
    import resource
    print(f"\nwrote {report_dir / 'report.json'} and {report_dir / 'report.md'}")
    print(f"peak RSS: {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024:.0f} MB")


def markdown(rep: dict) -> str:
    L = [f"# TFLite export - {rep['window_seconds']:g} s windows (hop {rep['hop_seconds']:g} s)",
         f"Eval: ESC-50 fold {rep['eval_fold']}, AudioSet head, max over windows per clip. "
         f"Calibration: {rep['calibration']}.", "",
         "| model | mode | backbone size | TFLM arena | emb cosine mean / min | AS top-1 agree | ESC-50 mAP | top-1 "
         "| TFLM vs TFLite emb cos |", "|---|---|---|---|---|---|---|---|---|"]
    for n, m in rep["models"].items():
        L.append(f"| {n} | fp32 (PyTorch) | {m['backbone_float32_bytes'] / 1024:.0f} KB (TFLite fp32) | - | 1 / 1 | 1 "
                 f"| {m['esc50_fp32_torch']['mAP']:.3f} | {m['esc50_fp32_torch']['top1_acc']:.3f} | - |")
        for mode, q in m["quant"].items():
            f = q["fidelity"]
            L.append(f"| {n} | {mode} | {q['backbone_bytes'] / 1024:.0f} KB | {q['tflm'].get('min_arena_bytes', 0) / 1024:.0f} KB"
                     f" | {f['block_emb']['cos_mean']:.4f} / {f['block_emb']['cos_min']:.3f}"
                     f" | {f['logits']['top1_agreement']:.3f} | {q['esc50']['mAP']:.3f} | {q['esc50']['top1_acc']:.3f} |"
                     f" {q['tflm'].get('emb_cos_vs_tflite_mean', float('nan')):.4f} |")
    L += ["", "Hazard-relevant class AP:", "", "| model | mode | " + " | ".join(HAZARD) + " |",
          "|---|---|" + "---|" * len(HAZARD)]
    for n, m in rep["models"].items():
        rows = [("fp32", m["esc50_fp32_torch"])] + [(mode, q["esc50"]) for mode, q in m["quant"].items()]
        for mode, e in rows:
            L.append(f"| {n} | {mode} | " + " | ".join(f"{e['hazard_ap'][c]:.3f}" for c in HAZARD) + " |")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    main()
