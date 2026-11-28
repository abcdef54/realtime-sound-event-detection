"""Run the three-level SINS dog-bark listening review at http://localhost:8776."""
import argparse
import json
from http.server import ThreadingHTTPServer
from pathlib import Path

from review_server import Review, handler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8776)
    args = parser.parse_args()
    root = Path("results/hazard_review")
    source = root / "far_near_ladder_v4"
    folder = root / "dog_bark_context"
    folder.mkdir(exist_ok=True)
    manifest = json.loads((source / "items.json").read_text())
    items = {item["id"]: item for item in manifest["items"]}
    clips = []
    for level in (6, 10, 20):
        item = items[f"dog_bark_sins_p{level}dB"]
        if not (source / "audio" / item["audio"]).is_file():
            raise FileNotFoundError(item["audio"])
        clips.append({"id": item["id"], "audio": item["audio"], "level": level})
    data = {"title": "Tiếng chó sủa trong nền nhà SINS", "items": clips,
            "options": ["no_alert", "borderline", "alert"]}
    (folder / "items.json").write_text(json.dumps(data, ensure_ascii=False))
    review = Review(folder, folder / "labels.csv")
    review.audio = (source / "audio").resolve()
    page = Path(__file__).with_suffix(".html").read_text()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), handler(review, page))
    print(f"Open http://localhost:{args.port} | Ratings: {review.labels_file}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
