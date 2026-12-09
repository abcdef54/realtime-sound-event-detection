"""Capture one complete benchmark block from the board's serial console and save it.

    . ~/esp/esp-idf/export.sh && python rsed_c/host/collect_bench.py --label dcache64 \
        --out research/benchmark_results/esp32s3_latency

The firmware repeats its benchmark forever, printing a block between
'=== rsed bench start' and '=== rsed bench done'. This waits for the next complete block
(the first one may be cut off), then writes <label>.log (raw lines) and <label>.json
(parsed RESULT / SKIP / OPTYPE / LAYER lines) to --out.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import serial


def capture(port: str, timeout_s: float) -> list[str]:
    p = serial.Serial()
    p.port, p.baudrate, p.timeout = port, 115200, 0.5
    p.dtr = p.rts = False  # do not reset the board or put it into download mode
    for _ in range(40):
        try:
            p.open()
            break
        except serial.SerialException:
            time.sleep(0.5)
    end, buf, block, inside = time.time() + timeout_s, b"", [], False
    try:
        while time.time() < end:
            buf += p.read(4096)
            *lines, buf = buf.split(b"\n")
            for raw in lines:
                line = raw.decode(errors="replace").rstrip("\r")
                if line.startswith("=== rsed bench start"):
                    block, inside = [line], True
                elif inside:
                    block.append(line)
                    if line.startswith("=== rsed bench done"):
                        return block
    finally:
        p.close()
    raise TimeoutError(f"no complete benchmark block within {timeout_s:.0f} s")


def parse(block: list[str]) -> dict:
    out = {"board": {}, "results": [], "skips": [], "optypes": [], "layers": []}
    seen = set()
    for line in block:
        f = line.split()
        if not f:
            continue
        if f[0] == "BOARD":
            out["board"] = dict(kv.split("=", 1) for kv in f[1:])
        elif f[0] == "RESULT" and len(f) in (11, 12):
            key = tuple(f[1:4])
            if key in seen:  # the profiled run repeats a configuration; keep the first
                continue
            seen.add(key)
            out["results"].append({"model": f[1], "arena": f[2], "cores": int(f[3]), "arena_kb": int(f[4]),
                                   "first_ms": float(f[5]), "median_ms": float(f[6]), "min_ms": float(f[7]),
                                   "max_ms": float(f[8]), "runs": int(f[9]), "check": f[10]})
            if len(f) == 12:
                out["results"][-1]["p95_ms"] = float(f[11])
        elif f[0] in ("STEM_CHECK", "POINTWISE_CHECK") and len(f) == 4:
            passed, probes = map(int, f[2].split("/"))
            check = {"model": f[1], "passed": passed, "probes": probes, "status": f[3]}
            out.setdefault(f"{f[0].lower()}s", []).append(check)
        elif f[0] == "SKIP":
            out["skips"].append({"model": f[1], "arena": f[2], "cores": int(f[3]), "reason": " ".join(f[4:])})
        elif f[0] == "OPTYPE":
            out["optypes"].append({"model": f[1], "op": f[2], "count": int(f[3]), "ms": float(f[4])})
        elif f[0] == "LAYER":
            out["layers"].append({"model": f[1], "index": int(f[2]), "op": f[3], "ms": float(f[4])})
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", default="/dev/ttyACM0")
    ap.add_argument("--label", required=True)
    ap.add_argument("--out", type=Path, default=Path("research/benchmark_results/esp32s3_latency"))
    ap.add_argument("--timeout", type=float, default=900)
    args = ap.parse_args()
    block = capture(args.port, args.timeout)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / f"{args.label}.log").write_text("\n".join(block) + "\n")
    data = parse(block)
    (args.out / f"{args.label}.json").write_text(json.dumps(data, indent=2) + "\n")
    for r in data["results"]:
        print(f"{r['model']:28s} {r['arena']:8s} {r['cores']}c  arena {r['arena_kb']:5d} KB  "
              f"median {r['median_ms']:9.1f} ms  ({r['check']})")
    for s in data["skips"]:
        print(f"{s['model']:28s} {s['arena']:8s} {s['cores']}c  skipped: {s['reason']}")


if __name__ == "__main__":
    main()
