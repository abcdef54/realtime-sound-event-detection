"""Hard RSS cap for heavy jobs: on WSL an out-of-memory process can take down the whole VM, so a
watchdog thread kills *this* process first if its resident memory exceeds the limit."""
from __future__ import annotations

import os
import sys
import threading
import time


def rss_mb() -> float:
    with open("/proc/self/status") as f:
        for line in f:
            if line.startswith("VmRSS:"):
                return int(line.split()[1]) / 1024
    return 0.0


def start_memory_guard(limit_mb: float = 2500, interval_s: float = 0.25) -> None:
    if not os.path.exists("/proc/self/status") or limit_mb <= 0:
        return

    def watch():
        while True:
            used = rss_mb()
            if used > limit_mb:
                sys.stderr.write(f"\n[memguard] RSS {used:.0f} MB > limit {limit_mb:.0f} MB - aborting this "
                                 "process to protect the system (raise with --max-rss-mb)\n")
                sys.stderr.flush()
                os._exit(3)
            time.sleep(interval_s)

    threading.Thread(target=watch, daemon=True, name="memguard").start()
