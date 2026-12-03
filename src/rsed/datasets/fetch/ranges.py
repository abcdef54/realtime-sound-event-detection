"""Download HTTP byte ranges into a resumable, sparse work file."""

import json
import os
import random
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen


BUFFER_SIZE = 512 * 1024
CHUNK_SIZE = 128 * 1024 * 1024
CONTENT_RANGE = re.compile(r"bytes (\d+)-(\d+)/(\d+)")


def request_range(url, start, stop):
    request = Request(url, headers={
        "User-Agent": "rsed-research-dataset-download/1.0",
        "Accept-Encoding": "identity",
        "Range": f"bytes={start}-{stop - 1}",
    })
    response = urlopen(request, timeout=60)
    match = CONTENT_RANGE.fullmatch(response.headers.get("Content-Range", ""))
    if response.status != 206 or match is None:
        response.close()
        raise ValueError(f"Server did not honor byte range {start}-{stop - 1}")
    content_start, content_end, total = map(int, match.groups())
    if content_start != start or content_end != stop - 1:
        response.close()
        raise ValueError(f"Wrong range {content_start}-{content_end} rather than {start}-{stop - 1}")
    return response, total


def write_state(path, state):
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(state) + "\n")
    tmp.replace(path)


def copy_range(fd, urls, start, stop, expected_total):
    position = start
    last_error = None
    for attempt in range(8):
        try:
            response, total = request_range(urls[attempt % len(urls)], position, stop)
            with response:
                if total != expected_total:
                    raise ValueError(f"Download has inconsistent length {total}, expected {expected_total}")
                while position < stop:
                    chunk = response.read(min(BUFFER_SIZE, stop - position))
                    if not chunk:
                        raise EOFError(f"Transfer stopped at byte {position}")
                    data = memoryview(chunk)
                    while data:
                        length = os.pwrite(fd, data, position)
                        if length == 0:
                            raise OSError("Download destination accepted zero bytes")
                        position += length
                        data = data[length:]
            return
        except OSError as error:
            if error.errno in (27, 28, 122):
                raise
            last_error = error
        except (EOFError, HTTPException, ValueError) as error:
            last_error = error
        delay = max(3, min(60, 2**attempt + random.random()))
        if isinstance(last_error, HTTPError) and last_error.code == 429:
            retry_after = last_error.headers.get("Retry-After", "")
            delay = max(delay, min(120, int(retry_after)) if retry_after.isdigit() else 60)
        print(f"Retrying byte range {position}-{stop - 1} after {last_error} ({delay:.0f}s)", flush=True)
        time.sleep(delay)
    raise RuntimeError(f"Failed to download byte range {position}-{stop - 1}: {last_error}")


def fetch_ranges(partial, urls, workers, total=None, regions=None):
    if total is None:
        for url in urls:
            try:
                response, total = request_range(url, 0, 1)
                response.close()
                break
            except (OSError, ValueError) as error:
                print(f"Range probe for {partial.name}: {error}", flush=True)
    if total is None:
        raise RuntimeError(f"Could not get HTTP range metadata for {partial.name}")

    state_path = Path(str(partial) + ".ranges.json")
    if state_path.is_file():
        state = json.loads(state_path.read_text())
        if not partial.is_file() or state["size"] != total:
            raise RuntimeError(f"Inconsistent download state for {partial}")
    else:
        initial = partial.stat().st_size if partial.is_file() and regions is None else 0
        if initial > total:
            raise RuntimeError(f"Partial download is larger than the source for {partial}")
        if not partial.is_file():
            partial.touch(exist_ok=False)
        state = {"size": total, "prefix": initial, "chunk_size": CHUNK_SIZE, "complete": []}
        if regions is not None:
            state["regions"] = regions
        write_state(state_path, state)

    completed = set(state["complete"])
    if regions is not None and [tuple(region) for region in state.get("regions", [])] != regions:
        raise RuntimeError(f"Saved byte ranges differ for {partial}")
    extent = state.get("regions", [(state["prefix"], total)])
    remaining = [(start, min(start + state["chunk_size"], stop))
                 for left, stop in extent for start in range(left, stop, state["chunk_size"])
                 if start not in completed]
    wanted = total if regions is None else sum(stop - start for start, stop in extent)
    done = wanted - sum(stop - start for start, stop in remaining)
    print(f"{partial.name}: {done:,}/{wanted:,} bytes verified as received, {workers} HTTP workers", flush=True)

    fd = os.open(partial, os.O_RDWR)
    try:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            pending = {pool.submit(copy_range, fd, urls, start, stop, total): (start, stop) for start, stop in remaining}
            for job in as_completed(pending):
                start, stop = pending[job]
                job.result()
                state["complete"].append(start)
                write_state(state_path, state)
                done += stop - start
                print(f"{partial.name}: {done:,}/{wanted:,} bytes ({done / wanted:.1%})", flush=True)
        os.fsync(fd)
    finally:
        os.close(fd)
    return state_path
