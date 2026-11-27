"""Download the CochlScene split ZIP volumes (Zenodo 7080122, CC BY-SA 3.0) to a staging folder, check MD5,
copy each volume sequentially to slow external storage, check MD5 again on the copy, delete the staging copy.

The next volume downloads while the previous one is copied. Re-running resumes: volumes verified at the
target (a `.<name>.md5ok` marker) are skipped and partial downloads continue from their range state.
The volumes are kept as they are (no extraction); read members with split_zip.SplitZip.

    python scripts/anomaly_datasets/cochlscene_to_usb.py --staging /mnt/d/rsed_staging/cochlscene \
        --target /mnt/e/datasets/cochlscene 2>&1 | tee -a results/logs/cochlscene_transfer.log
"""
import argparse
import hashlib
import os
import queue
import threading
import time
from pathlib import Path

import download  # resumable ranged downloader (same folder)
import range_download
from download import fetch, urls

RECORD = 7080122
VOLUMES = {  # name: md5 (Zenodo API)
    "CochlScene.zip": "492b955f93aa74287caec1c86a83235f",
    "CochlScene.z01": "9ee5c5329f068bc1745d4497da74716b",
    "CochlScene.z02": "c72d0c9c31d8e615b3da8489557fe41d",
    "CochlScene.z03": "30038e305952803465c8f9f62e317a8d",
    "CochlScene.z04": "e7f7cbcda3f411f3a9c3f4ccd4adf7bc",
    "CochlScene.z05": "9550f2b73894c83742cde422d0b2cac4",
}


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def md5(path):
    d = hashlib.md5()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(8 << 20), b""):
            d.update(block)
    return d.hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--staging", type=Path, required=True)
    ap.add_argument("--target", type=Path, required=True)
    ap.add_argument("--workers", type=int, default=8, help="HTTP range workers")
    ap.add_argument("--retries", type=int, default=6, help="attempts per volume when Zenodo is unavailable")
    args = ap.parse_args()
    # download.fetch hard-codes 16 workers; route it through the same function with --workers
    download.fetch_ranges = lambda partial, sources, workers, **kw: range_download.fetch_ranges(
        partial, sources, args.workers, **kw)
    args.staging.mkdir(parents=True, exist_ok=True)
    args.target.mkdir(parents=True, exist_ok=True)
    marker = lambda name: args.target / f".{name}.md5ok"  # noqa: E731
    todo = [(n, c) for n, c in VOLUMES.items() if not marker(n).exists()]
    log(f"{len(VOLUMES) - len(todo)} volume(s) already at the target; to do: {[n for n, _ in todo]}")
    q: queue.Queue = queue.Queue(maxsize=1)
    errors = []

    def downloader():
        try:
            for name, checksum in todo:
                for attempt in range(1, args.retries + 1):
                    try:
                        log(f"downloading {name} (attempt {attempt})")
                        path = fetch(args.staging / name, urls(RECORD, name), checksum, ranged=True)
                        break
                    except RuntimeError as e:  # e.g. HTTP 503 on the range probe
                        if attempt == args.retries:
                            raise
                        log(f"{name}: {e}; retrying in {60 * attempt} s")
                        time.sleep(60 * attempt)
                log(f"downloaded and md5-checked {name}")
                q.put((path, name, checksum))
        except Exception as e:  # noqa: BLE001
            errors.append(e)
        finally:
            q.put(None)

    threading.Thread(target=downloader, daemon=True).start()
    while (item := q.get()) is not None:
        src, name, checksum = item
        dst, tmp = args.target / name, args.target / f"{name}.partial"
        t0 = time.time()
        with open(src, "rb") as fi, open(tmp, "wb") as fo:
            for block in iter(lambda: fi.read(16 << 20), b""):
                fo.write(block)
            fo.flush()
            os.fsync(fo.fileno())
        mb = src.stat().st_size / 1e6
        log(f"copied {name}: {mb:,.0f} MB in {time.time() - t0:,.0f} s ({mb / (time.time() - t0):.1f} MB/s)")
        if (got := md5(tmp)) != checksum:
            tmp.unlink()
            raise RuntimeError(f"MD5 mismatch on the copy of {name}: {got} != {checksum}")
        tmp.replace(dst)
        marker(name).write_text(checksum + "\n")
        src.unlink()
        log(f"verified {name} at the target (md5 ok), removed staging copy")
    if errors:
        raise errors[0]
    log("all CochlScene volumes are at the target and verified")


if __name__ == "__main__":
    main()
