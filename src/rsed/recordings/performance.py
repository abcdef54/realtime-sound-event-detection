"""Per-prediction wall time and sampled process memory. No global high-water marks."""
from __future__ import annotations

import os
import sys
from threading import Event, Thread
from time import perf_counter


def rss():
    """Resident bytes of this process. A missing measurement stays unavailable."""
    try:
        if sys.platform.startswith("linux"):
            with open("/proc/self/statm") as f:
                return int(f.read().split()[1]) * os.sysconf("SC_PAGE_SIZE")
        if sys.platform == "win32":
            import ctypes as c
            # PROCESS_MEMORY_COUNTERS starts with two DWORDs and eight SIZE_Ts.
            class Counters(c.Structure):
                _fields_ = [("cb", c.c_uint32), ("faults", c.c_uint32), ("values", c.c_size_t * 8)]
            counters = Counters()
            counters.cb = c.sizeof(counters)
            handle = c.c_void_p(-1)  # GetCurrentProcess pseudo-handle
            if c.windll.psapi.GetProcessMemoryInfo(handle, c.byref(counters), counters.cb):
                return counters.values[1]
    except (AttributeError, IndexError, ValueError, OSError):
        pass
    return None


class Profile:
    def __init__(self):
        self.stop = Event()
        self.peak = None

    def _sample(self):
        while not self.stop.wait(.02):
            self.peak = max(self.peak, rss() or 0)

    def __enter__(self):
        self.before = self.peak = rss()
        if self.before is not None:
            self.worker = Thread(target=self._sample, daemon=True)
            self.worker.start()
        self.start = perf_counter()
        return self

    def __exit__(self, *_):
        self.ms = (perf_counter() - self.start) * 1000
        self.stop.set()
        if self.before is not None:
            self.worker.join()
            self.peak = max(self.peak, rss() or 0)

    def attach(self, doc, seconds, *, cached=False):
        windows = len(doc.get("window_starts") or doc.get("windows") or [])
        values = dict(elapsed_ms=self.ms, real_time_factor=self.ms / (seconds * 1000), cache_hit=int(cached))
        if windows:
            values["mean_window_ms"] = self.ms / windows
        if self.peak is not None:
            values.update(process_peak_bytes=self.peak, process_growth_bytes=self.peak - self.before)
        doc.setdefault("performance", {}).update(values)
        return doc


def describe(doc):
    p = doc.get("performance", {})
    parts = []
    if "elapsed_ms" in p:
        parts.append(f"{p['elapsed_ms']:.1f} ms")
    if "real_time_factor" in p:
        parts.append(f"RTF {p['real_time_factor']:.3f}")
    if "process_peak_bytes" in p:
        parts.append(f"RSS {p['process_peak_bytes'] / 2**20:.1f} MiB")
    if "invoke_ms" in p:
        parts.append(f"ESP32 {p['invoke_ms']:.1f} ms")
    if "tensor_arena_bytes" in p:
        parts.append(f"Arena {p['tensor_arena_bytes'] / 1024:.0f} KiB")
    if p.get("cache_hit"):
        parts.append("cache")
    return "  ·  ".join(parts)
