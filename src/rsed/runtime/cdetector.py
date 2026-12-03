"""The C detector (rsed_c/core/rsed_detector.c) on the PC: its configuration header from a bundle, and a runner.

    rsed build c-header strix_3.2        # -> rsed_c/core/models/strix_3_2.h (the board build includes it)
    run("strix_3.2", main, extra, row)   # gcc-built rsed_c/tests/detector_cli on int8 features -> per-site decisions

The header defines `rsed_cfg_<slug>`: the feature layout of the int8 model (output tensors, dequantisation), the
heads, every hazard's score source and k-of-n rule, the fallback, the relabelling rules and every site (thresholds,
and for a calibrated OR the table of its logit and score for every direct int8 value with the site's offsets, computed
with numpy exactly as rsed.detector computes them). A score source the C detector does not implement is an error.
"""
from __future__ import annotations

import re
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from rsed.detector import Detector, bundle_path
from rsed.detector.sources import CalibratedOr, ContextHeadOutput, HeadOutput, sigmoid
from rsed.detector.spec import SPEC_FILE, sha256

ROOT = Path(__file__).resolve().parents[3]  # the repository (rsed_c/ sits next to src/)
CORE = ROOT / "rsed_c/core"
OUT = CORE / "models"


def flit(v) -> str:
    """A C float literal that round-trips float32 (always with a decimal point or exponent)."""
    v = float(np.float32(v))
    if np.isinf(v):
        return "INFINITY" if v > 0 else "-INFINITY"
    s = f"{v:.9g}"
    return s + ("f" if any(ch in s for ch in ".e") else ".0f")


def floats(a) -> str:
    vals = [flit(v) for v in np.asarray(a, np.float32).ravel()]
    return ",\n".join("    " + ", ".join(vals[i:i + 8]) for i in range(0, len(vals), 8))


def slug(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "_", name).strip("_").lower()


def header(bundle: str) -> tuple[str, str]:
    """(file name, text) of the C header of a bundle."""
    det = Detector.load(bundle_path(bundle))
    spec, layout, s = det.spec, det.layout, slug(bundle)
    order = list(layout.output_order)
    q = __import__("json").loads((det.bundle / spec.feature_metadata).read_text())["int8"]["outputs"]
    segs = [(n, order.index(n), int(np.prod(q[n]["shape"])), q[n]["scale"], q[n]["zero_point"])
            for n in (*layout.main_outputs, *layout.extra_outputs)]
    n_main = int(sum(g[2] for g in segs[:len(layout.main_outputs)]))
    n_extra = int(sum(g[2] for g in segs[len(layout.main_outputs):]))
    direct_seg = len(layout.main_outputs) - 1
    n_direct = len(layout.direct_classes)
    assert segs[direct_seg][0] == "direct" and segs[direct_seg][2] == n_direct

    # heads: how each is read (plain or with context, main or main + extra)
    use: dict[str, tuple[int, int]] = {}
    for h in spec.hazards:
        src = h.source
        if isinstance(src, ContextHeadOutput):
            mode = (src.context_windows, int(src.with_extra))
        elif isinstance(src, HeadOutput):
            mode = (1, 0)
        elif isinstance(src, CalibratedOr):
            continue
        else:
            raise SystemExit(f"{bundle}: hazard {h.key}: score source '{src.type}' is not implemented in C")
        for name in src.heads():
            if use.setdefault(name, mode) != mode:
                raise SystemExit(f"{bundle}: head {name} is read in two ways")
    head_names = [n for n in spec.heads if n in use]
    arrays, head_lines = [], []
    for i, name in enumerate(head_names):
        hd, (ctx, extra) = det.heads[name], use[name]
        n_inputs = n_main + (n_extra if extra else 0)
        assert hd.hidden_weight is None and len(hd.mean) == n_inputs * (2 if ctx > 1 else 1), name
        for part, a in (("mean", hd.mean), ("std", hd.std), ("w", hd.weight), ("b", hd.bias)):
            arrays.append(f"static const float rsed_{s}_h{i}_{part}[{np.asarray(a).size}] = {{\n{floats(a)}}};")
        head_lines.append(f"        {{{n_inputs}, {len(hd.keys)}, {extra}, {ctx}, rsed_{s}_h{i}_mean, rsed_{s}_h{i}_std, "
                          f"rsed_{s}_h{i}_w, rsed_{s}_h{i}_b}},  // {name}")

    # hazards
    hz_lines, or_hazards = [], {}
    for i, h in enumerate(spec.hazards):
        src, (k, n) = h.source, (h.rule.k, h.rule.n)
        if isinstance(src, CalibratedOr):
            cols = [[layout.direct_classes.index(c) for c in part] for part in src.part_classes]
            or_hazards[i] = src
            counts = ", ".join(str(len(c)) for c in cols)
            colsets = ", ".join("{" + ", ".join(map(str, c)) + "}" for c in cols)
            hz_lines.append(f'        {{"{h.key}", RSED_SOURCE_CALIBRATED_OR, 0, 0, {len(cols)}, {{{counts}}}, {{{colsets}}}, '
                            f'{k}, {n}}},')
        else:
            (name,) = src.heads()
            out = list(det.heads[name].keys).index(src.output) if isinstance(src, HeadOutput) else 0
            hz_lines.append(f'        {{"{h.key}", RSED_SOURCE_HEAD, {head_names.index(name)}, {out}, 0, {{0}}, {{{{0}}}}, '
                            f'{k}, {n}}},')

    # sites; a calibrated OR gets its tables: logit and score of every direct int8 value per part
    dq = q["direct"]
    deq = (np.arange(-128, 128).astype(np.float32) - np.float32(dq["zero_point"])) * np.float32(dq["scale"])
    site_lines = []
    for si, (sname, site) in enumerate(spec.sites.items()):
        or_logit, or_score = ["NULL"] * len(spec.hazards), ["NULL"] * len(spec.hazards)
        for i, src in or_hazards.items():
            off = site.params[spec.hazards[i].key]["offsets"]
            logit = np.concatenate([deq - o for o in off]).astype(np.float32)  # as CalibratedOr.combine (float32)
            score = sigmoid(logit)
            arrays.append(f"static const float rsed_{s}_s{si}_or{i}_logit[{logit.size}] = {{\n{floats(logit)}}};")
            arrays.append(f"static const float rsed_{s}_s{si}_or{i}_score[{score.size}] = {{\n{floats(score)}}};")
            or_logit[i], or_score[i] = f"rsed_{s}_s{si}_or{i}_logit", f"rsed_{s}_s{si}_or{i}_score"
        prim = ", ".join(flit(site.thresholds[h.key][0]) for h in spec.hazards)
        fall = ", ".join(flit(site.thresholds[h.key][1]) for h in spec.hazards)
        site_lines.append(f'        {{"{sname}", {{{prim}}},\n         {{{fall}}},\n         {{{", ".join(or_logit)}}},\n'
                          f'         {{{", ".join(or_score)}}}}},')
    keys = spec.keys
    rel = [f"{{{keys.index(r.rename)}, {keys.index(r.to)}, {flit(r.theta)}}}" for r in spec.relabelling]
    fb = spec.fallback
    w = [1.0] * fb.windows if fb.weights == "equal" else [0.7 ** k for k in range(fb.windows)]
    seg_lines = [f'        {{"{n}", {i}, {ln}, {flit(sc)}, {zp}}},' for n, i, ln, sc, zp in segs]
    text = f"""// Generated by rsed.runtime.cdetector (rsed build c-header) from src/rsed/metadata/detectors/{bundle}/ - do not edit.
// {spec.name}: {spec.backbone} int8 feature model {spec.feature_model} ({n_main} + {n_extra} features),
// heads {", ".join(head_names)}; sites {", ".join(spec.sites)}.
#pragma once
#include <math.h>
#include <stddef.h>

#include "rsed_detector.h"

{chr(10).join(arrays)}

static const rsed_detector_cfg_t rsed_cfg_{s} = {{
    "{spec.name}",
    "{sha256(det.bundle / SPEC_FILE)}",
    "{spec.files_sha256[spec.feature_model]}",
    {len(segs)},
    {{
{chr(10).join(seg_lines)}
    }},
    {n_main}, {n_extra}, {n_direct}, {direct_seg},
    {len(head_names)},
    {{
{chr(10).join(head_lines)}
    }},
    {len(spec.hazards)},
    {{
{chr(10).join(hz_lines)}
    }},
    {fb.windows}, {{{", ".join(flit(v) for v in w)}}}, {int(fb.values == "logit")},
    {len(rel)}, {{{", ".join(rel)}}},
    {len(spec.sites)},
    {{
{chr(10).join(site_lines)}
    }},
}};
"""
    return f"{s}.h", text


def write_header(bundle: str) -> Path:
    name, text = header(bundle)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(text)
    return OUT / name


def build_cli(bundle: str, out_dir: Path) -> Path:
    """gcc build of rsed_c/tests/detector_cli with the bundle's header (written to out_dir, not to rsed_c)."""
    name, text = header(bundle)
    (out_dir / "models").mkdir(parents=True, exist_ok=True)
    (out_dir / "models" / name).write_text(text)
    exe = out_dir / f"detector_cli_{slug(bundle)}"
    subprocess.run(["gcc", "-O2", "-std=c99", "-ffp-contract=off", "-Wall", "-Wextra", "-Werror", "-I", str(out_dir),
                    "-I", str(CORE), f'-DRSED_MODEL_HEADER="models/{name}"', f"-DRSED_CFG=rsed_cfg_{slug(bundle)}",
                    str(CORE / "rsed_detector.c"), str(ROOT / "rsed_c/tests/detector_cli.c"), "-lm", "-o", str(exe)],
                   check=True)
    return exe


@dataclass
class CDecisions:
    """Per site (in the spec's site order): (W, H) scores, primary, fallback, fired and (W,) onsets."""
    sites: list[str]
    scores: np.ndarray  # (S, W, H)
    primary: np.ndarray
    fallback: np.ndarray
    fired: np.ndarray
    onset: np.ndarray  # (S, W)


def run(bundle: str, main: np.ndarray, extra: np.ndarray, row: np.ndarray, exe: Path | None = None) -> CDecisions:
    """The C detector over int8 features (main, extra) of streams `row` (windows in time order)."""
    det = Detector.load(bundle_path(bundle))
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        exe = exe or build_cli(bundle, d)
        feats = np.hstack([main, extra]).astype(np.int8)
        n, nf = feats.shape
        rec = np.zeros(n, dtype=[("id", "<i4"), ("f", "i1", (nf,))])
        rec["id"], rec["f"] = row, feats
        with open(d / "in.bin", "wb") as f:
            np.array([n, nf], "<i4").tofile(f)
            rec.tofile(f)
        subprocess.run([str(exe), str(d / "in.bin"), str(d / "out.bin")], check=True)
        H, S = len(det.keys), len(det.spec.sites)
        out = np.fromfile(d / "out.bin", dtype=[("score", "<f4", (H,)), ("primary", "u1", (H,)), ("fallback", "u1", (H,)),
                                                ("fired", "u1", (H,)), ("onset", "u1")]).reshape(n, S)
    t = lambda a: np.ascontiguousarray(np.moveaxis(a, 1, 0))  # noqa: E731  (W, S, ...) -> (S, W, ...)
    return CDecisions(list(det.spec.sites), t(out["score"]), t(out["primary"]).astype(bool), t(out["fallback"]).astype(bool),
                      t(out["fired"]).astype(bool), t(out["onset"]).astype(bool))
