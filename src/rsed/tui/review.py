"""Own a single loopback-only recording review server for the TUI session."""
from __future__ import annotations

import os
import shutil
import subprocess
import webbrowser
from http.server import ThreadingHTTPServer
from threading import Thread
from urllib.parse import urlencode

from ..recordings import RecordingStore
from ..review.server import APPS, RecordingsAPI, make_handler


def open_browser(url: str) -> bool:
    try:
        if os.environ.get("WSL_DISTRO_NAME") and not os.environ.get("BROWSER"):
            launcher = shutil.which("rundll32.exe")
            if launcher:
                subprocess.Popen([launcher, "url.dll,FileProtocolHandler", url],
                                 stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return True
        return webbrowser.open_new_tab(url)
    except (OSError, webbrowser.Error):
        return False


class ReviewSession:
    def __init__(self, store: RecordingStore):
        self.store = store
        self.server: ThreadingHTTPServer | None = None

    def open(self, slug: str, source: str, profile: str, timestamp: float | None = None, *,
             event_index: int | None = None, launch: bool = True) -> tuple[str, bool]:
        if self.server is None:
            handler = make_handler(APPS / "real_life", self.store.root, RecordingsAPI(self.store))
            self.server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
            self.thread = Thread(target=self.server.serve_forever, args=(0.1,), daemon=True)
            self.thread.start()
        params = {"source": source, "profile": profile}
        if event_index is not None:
            params["event"] = str(event_index)
        part = 1
        if timestamp is not None:
            meta = self.store.meta(slug)
            timestamp = min(max(timestamp, 0), max(0, meta["duration"] - 0.001))
            params["t"] = str(timestamp)
            part = next((p["index"] for p in meta.get("parts", []) if p["start"] <= timestamp < p["end"]), 1)
        page = "events.html" if source.endswith(".json") else ""
        url = f"http://127.0.0.1:{self.server.server_port}/{page}?{urlencode(params)}#{slug}/{part}"
        return url, launch and open_browser(url)

    def close(self) -> None:
        if self.server is not None:
            self.server.shutdown()
            self.thread.join()
            self.server.server_close()
            self.server = None
