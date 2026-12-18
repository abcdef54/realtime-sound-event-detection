"""The C detector (rsed_c/core/rsed_detector.c) on the PC: its configuration header from a bundle, and a runner.

    rsed build c-header strix_4.0        # -> rsed_c/core/models/strix_4_0.h (the board build includes it)
    run("strix_4.0", main, extra, row)   # gcc-built rsed_c/tests/detector_cli on int8 features -> per-site decisions

The header defines `rsed_cfg_<slug>`: the feature layout of the int8 model (output tensors, dequantisation), the
heads, every hazard's score source and k-of-n rule, the fallback, the relabelling rules and every site (thresholds,
and for a calibrated OR the table of its logit and score for every direct int8 value with the site's offsets, computed
with numpy exactly as rsed.detector computes them). A score source the C detector does not implement is an error.
"""
from __future__ import annotations

import json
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
    if np.isnan(v):
        return "NAN"
    if np.isinf(v):
        return "INFINITY" if v > 0 else "-INFINITY"
    s = f"{v:.9g}"
    return s + ("f" if any(ch in s for ch in ".e") else ".0f")


def floats(a) -> str:
    vals = [flit(v) for v in np.asarray(a, np.float32).ravel()]
    return ",\n".join("    " + ", ".join(vals[i:i + 8]) for i in range(0, len(vals), 8))


def slug(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "_", name).strip("_").lower()


@dataclass
class _Segments:
    """The int8 output tensors the detector reads, in feature order: (name, tensor index, values, scale, zero point)."""
    segs: list[tuple[str, int, int, float, int]]
    n_main: int
    n_extra: int
    direct_seg: int  # index of the direct-logit segment (the last main one)
    quant: dict  # the metadata's int8 output quantisation


def _segments(det: Detector) -> _Segments:
    layout, order = det.layout, list(det.layout.output_order)
    q = json.loads((det.bundle / det.spec.feature_metadata).read_text())["int8"]["outputs"]
    segs = [(n, order.index(n), int(np.prod(q[n]["shape"])), q[n]["scale"], q[n]["zero_point"])
            for n in (*layout.main_outputs, *layout.extra_outputs)]
    k = len(layout.main_outputs)
    out = _Segments(segs, int(sum(g[2] for g in segs[:k])), int(sum(g[2] for g in segs[k:])), k - 1, q)
    assert segs[out.direct_seg][0] == "direct" and segs[out.direct_seg][2] == len(layout.direct_classes)
    return out


def _head_contexts(bundle: str, det: Detector) -> dict[str, int]:
    """The context windows each head is read with. One way per head; unknown sources fail."""
    use: dict[str, int] = {}
    for h in det.spec.hazards:
        src = h.source
        if isinstance(src, CalibratedOr):
            continue
        if not isinstance(src, (HeadOutput, ContextHeadOutput)):
            raise SystemExit(f"{bundle}: hazard {h.key}: score source '{src.type}' is not implemented in C")
        for name in src.heads():
            if use.setdefault(name, src.head_context()) != src.head_context():
                raise SystemExit(f"{bundle}: head {name} is read in two ways")
    return use


def _heads(det: Detector, use: dict, sg: _Segments, s: str) -> tuple[list[str], list[str], list[str]]:
    """(head names in spec order, C arrays, initialiser lines) of the heads the hazards read: every head reads the
    whole feature vector (the C struct's with_extra = 1)."""
    names = [n for n in det.spec.heads if n in use]
    arrays, lines = [], []
    for i, name in enumerate(names):
        hd, ctx, extra = det.heads[name], use[name], 1
        n_inputs = sg.n_main + sg.n_extra
        assert len(hd.mean) == n_inputs * (2 if ctx > 1 else 1), name
        for part, a in (("mean", hd.mean), ("std", hd.std), ("w", hd.weight), ("b", hd.bias)):
            arrays.append(f"static const float rsed_{s}_h{i}_{part}[{np.asarray(a).size}] = {{\n{floats(a)}}};")
        lines.append(f"        {{{n_inputs}, {len(hd.keys)}, {extra}, {ctx}, rsed_{s}_h{i}_mean, rsed_{s}_h{i}_std, "
                     f"rsed_{s}_h{i}_w, rsed_{s}_h{i}_b}},  // {name}")
    return names, arrays, lines


def _hazards(det: Detector, head_names: list[str]) -> tuple[list[str], dict[int, CalibratedOr]]:
    """(initialiser lines, calibrated-OR hazards by index)."""
    lines, or_hazards = [], {}
    for i, h in enumerate(det.spec.hazards):
        src, (k, n) = h.source, (h.rule.k, h.rule.n)
        if isinstance(src, CalibratedOr):
            cols = [[det.layout.direct_classes.index(c) for c in part] for part in src.part_classes]
            or_hazards[i] = src
            counts = ", ".join(str(len(c)) for c in cols)
            colsets = ", ".join("{" + ", ".join(map(str, c)) + "}" for c in cols)
            lines.append(f'        {{"{h.key}", RSED_SOURCE_CALIBRATED_OR, 0, 0, {len(cols)}, {{{counts}}}, {{{colsets}}}, '
                         f'{k}, {n}}},')
        else:
            (name,) = src.heads()
            out = list(det.heads[name].keys).index(src.output) if isinstance(src, HeadOutput) else 0
            lines.append(f'        {{"{h.key}", RSED_SOURCE_HEAD, {head_names.index(name)}, {out}, 0, {{0}}, {{{{0}}}}, '
                         f'{k}, {n}}},')
    return lines, or_hazards


def _sites(det: Detector, sg: _Segments, or_hazards: dict, s: str) -> tuple[list[str], list[str]]:
    """(C arrays, initialiser lines) of the sites; a calibrated OR gets its tables: logit and score of every direct
    int8 value per part, with the site's offsets."""
    spec, dq = det.spec, sg.quant["direct"]
    deq = (np.arange(-128, 128).astype(np.float32) - np.float32(dq["zero_point"])) * np.float32(dq["scale"])
    arrays, lines = [], []
    for si, (sname, site) in enumerate(spec.sites.items()):
        or_logit, or_score = ["NULL"] * len(spec.hazards), ["NULL"] * len(spec.hazards)
        for i in or_hazards:
            off = site.params[spec.hazards[i].key]["offsets"]
            logit = np.concatenate([deq - o for o in off]).astype(np.float32)  # as CalibratedOr.combine (float32)
            score = sigmoid(logit)
            arrays.append(f"static const float rsed_{s}_s{si}_or{i}_logit[{logit.size}] = {{\n{floats(logit)}}};")
            arrays.append(f"static const float rsed_{s}_s{si}_or{i}_score[{score.size}] = {{\n{floats(score)}}};")
            or_logit[i], or_score[i] = f"rsed_{s}_s{si}_or{i}_logit", f"rsed_{s}_s{si}_or{i}_score"
        prim = ", ".join(flit(site.thresholds[h.key][0]) for h in spec.hazards)
        fall = ", ".join(flit(site.thresholds[h.key][1]) for h in spec.hazards)
        shifts = ", ".join(flit(site.params.get(h.key, {}).get("logit_shift", 0.)) for h in spec.hazards)
        lines.append(f'        {{"{sname}", {{{prim}}},\n         {{{fall}}},\n         {{{", ".join(or_logit)}}},\n'
                     f'         {{{", ".join(or_score)}}},\n         {{{shifts}}}}},')
    return arrays, lines


def _early_alerts(det: Detector, slug: str) -> tuple[list[str], str]:
    if not any(site.early_alerts for site in det.spec.sites.values()):
        return [], "NULL"
    var = f"rsed_{slug}_early_alerts"
    rows = []
    for site in det.spec.sites.values():
        policies = []
        for key in det.keys:
            early = site.early_alerts.get(key)
            vals = ", ".join(flit(v) for v in early.weights) if early else "0"
            policies.append(f"        {{{int(early is not None)}, "
                            f"{early.windows if early else 0}, {flit(early.threshold if early else 0)}, {{{vals}}}}},")
        rows.append("    {\n" + "\n".join(policies) + "\n    },")
    array = f"static const rsed_early_alert_t {var}[][RSED_MAX_HAZARDS] = {{\n" + "\n".join(rows) + "\n};"
    return [array], var


def header(bundle: str) -> tuple[str, str]:
    """(file name, text) of the C header of a bundle."""
    det = Detector.load(bundle_path(bundle))
    spec, s = det.spec, slug(bundle)
    sg = _segments(det)
    head_names, head_arrays, head_lines = _heads(det, _head_contexts(bundle, det), sg, s)
    hz_lines, or_hazards = _hazards(det, head_names)
    site_arrays, site_lines = _sites(det, sg, or_hazards, s)
    early_arrays, early_alerts = _early_alerts(det, s)
    keys = spec.keys
    rel = [f"{{{keys.index(r.rename)}, {keys.index(r.to)}, {flit(r.theta)}}}" for r in spec.relabelling]
    fb = spec.fallback
    w = [1.0] * fb.windows if fb.weights == "equal" else [0.7 ** k for k in range(fb.windows)]
    seg_lines = [f'        {{"{n}", {i}, {ln}, {flit(sc)}, {zp}}},' for n, i, ln, sc, zp in sg.segs]
    nl = chr(10)
    text = f"""// Generated by rsed.runtime.cdetector (rsed build c-header) from src/rsed/resources/detectors/{bundle}/ - do not edit.
// {spec.name}: {spec.backbone} int8 feature model {spec.feature_model} ({sg.n_main} + {sg.n_extra} features),
// heads {", ".join(head_names)}; sites {", ".join(spec.sites)}.
#pragma once
#include <math.h>
#include <stddef.h>

#include "rsed_detector.h"

#if {sg.n_main + sg.n_extra} > RSED_MAX_FEATURES
#error "{spec.name}: more features than RSED_MAX_FEATURES"
#endif

{nl.join(head_arrays + site_arrays + early_arrays)}

static const rsed_detector_cfg_t rsed_cfg_{s} = {{
    "{spec.name}",
    "{sha256(det.bundle / SPEC_FILE)}",
    "{spec.files_sha256[spec.feature_model]}",
    {len(sg.segs)},
    {{
{nl.join(seg_lines)}
    }},
    {sg.n_main}, {sg.n_extra}, {len(det.layout.direct_classes)}, {sg.direct_seg},
    {len(head_names)},
    {{
{nl.join(head_lines)}
    }},
    {len(spec.hazards)},
    {{
{nl.join(hz_lines)}
    }},
    {fb.windows}, {{{", ".join(flit(v) for v in w)}}}, {int(fb.values == "logit")},
    {len(rel)}, {{{", ".join(rel)}}},
    {len(spec.sites)},
    {{
{nl.join(site_lines)}
    }},
    {early_alerts},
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

    def t(a):  # (W, S, ...) -> (S, W, ...)
        return np.ascontiguousarray(np.moveaxis(a, 1, 0))

    return CDecisions(list(det.spec.sites), t(out["score"]), t(out["primary"]).astype(bool), t(out["fallback"]).astype(bool),
                      t(out["fired"]).astype(bool), t(out["onset"]).astype(bool))
