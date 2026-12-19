"""Train a small waveform classifier on a labeled folder and write a detector package for RSED.

    python examples/detectors/train_waveform.py FOLDER --id my_sounds --out my_sounds.zip

The folder uses the format of `rsed benchmark run`: clip.json beside clip.wav. Needs the `desktop` and `export` extras.
The network is small enough for an ESP32 after `rsed detectors convert`. It is a start, not a tuned model.
"""
import argparse
from contextlib import closing, redirect_stdout
import hashlib
import io
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import soxr
import tensorflow as tf
from ai_edge_litert.interpreter import Interpreter

from rsed.recordings.dataset import scan

RATE, WINDOW, HOP = 16000, 16000, 8000  # One second, every half second.


def windows(pcm, events, labels):
    """Cut a 32 kHz recording. A window has a label when half of it, or half of the event, is inside."""
    audio = soxr.resample(pcm.astype(np.float32) / 32768, 32000, RATE)
    audio = np.pad(audio, (0, max(0, WINDOW - len(audio))))
    for start in range(0, len(audio) - WINDOW + 1, HOP):
        a, b = start / RATE, (start + WINDOW) / RATE
        target = np.zeros(len(labels), np.float32)
        for e in events:
            shared = min(b, e["end"]) - max(a, e["start"])
            if shared >= min(b - a, e["end"] - e["start"]) / 2:
                target[labels.index(e["hazard"])] = 1
        yield audio[start:start + WINDOW], target


def network(count, batch=None):
    layers = tf.keras.layers
    model = tf.keras.Sequential([tf.keras.Input((WINDOW,), batch_size=batch), layers.Reshape((WINDOW, 1, 1))])
    for filters, kernel, stride in ((16, 64, 8), (24, 9, 4), (32, 9, 4), (48, 9, 4)):
        model.add(layers.Conv2D(filters, (kernel, 1), (stride, 1), padding="same", activation="relu"))
    model.add(layers.GlobalAveragePooling2D())
    model.add(layers.Dense(count, activation="sigmoid"))
    return model


def package(path, name, labels, data, threshold):
    manifest = dict(
        manifest_version=1, api_version=1, id=name, name=name, version="1.0", runtime="tflite", model="model.tflite",
        artifacts={"model.tflite": hashlib.sha256(data).hexdigest()}, audio=dict(sample_rate=RATE, channels=1),
        labels=labels, profiles=["home"], capabilities=["window_scores"],
        windowing=dict(window_frames=WINDOW, hop_frames=HOP, tail="pad"), preprocessing=dict(type="waveform", layout="NT"),
        outputs=dict(type="window_scores", score_kind="probability", thresholds=[threshold] * len(labels)))
    with ZipFile(path, "w") as archive:
        archive.writestr("manifest.json", json.dumps(manifest, indent=2))
        archive.writestr("model.tflite", data)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("folder", type=Path)
    parser.add_argument("--id", required=True, help="Lowercase letters, digits, _ - and .")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--epochs", type=int, default=40)
    parser.add_argument("--threshold", type=float, default=0.5)
    args = parser.parse_args()
    tf.keras.utils.set_random_seed(0)

    with closing(scan(args.folder)[0].recordings(None)) as recordings:
        clips = [(pcm, doc["events"]) for pcm, doc in recordings if doc is not None]
    labels = sorted({e["hazard"] for _, events in clips for e in events})
    if len(clips) < 5 or not labels:
        raise SystemExit("Label at least five recordings.")
    # Every fifth recording only checks the result. Windows of one recording never go to both sides.
    sides = [], []
    for number, (pcm, events) in enumerate(clips):
        sides[number % 5 == 4].extend(windows(pcm, events, labels))
    (x, y), (check_x, check_y) = (map(np.array, zip(*side)) for side in sides)
    gain = np.random.default_rng(0).uniform(0.3, 1.5, (len(x), 1)).astype(np.float32)
    x, y = np.concatenate((x, np.clip(x * gain, -1, 1))), np.concatenate((y, y))

    model = network(len(labels))
    model.compile(tf.keras.optimizers.Adam(2e-3), "binary_crossentropy")
    model.fit(x, y, batch_size=32, epochs=args.epochs, verbose=0)
    found = model.predict(check_x, verbose=0) >= args.threshold
    print(f"{len(x) // 2} training windows, {len(check_x)} check windows")
    for i, label in enumerate(labels):
        real = check_y[:, i] > 0
        print(f"{label}: found {np.sum(found[:, i] & real)}/{real.sum()}, false {np.sum(found[:, i] & ~real)}/{(~real).sum()}")

    fixed = network(len(labels), batch=1)  # RSED needs a fixed input size.
    fixed.set_weights(model.get_weights())
    with redirect_stdout(io.StringIO()):  # TensorFlow lists every variable.
        data = tf.lite.TFLiteConverter.from_keras_model(fixed).convert()
    run = Interpreter(model_content=data)
    run.allocate_tensors()
    run.set_tensor(run.get_input_details()[0]["index"], check_x[:1])
    run.invoke()
    if not np.allclose(run.get_tensor(run.get_output_details()[0]["index"]), model.predict(check_x[:1], verbose=0), atol=1e-3):
        raise SystemExit("The exported model differs from the trained one.")
    package(args.out, args.id, labels, data, args.threshold)
    print(f"Saved {args.out}  {len(data) / 1000:.0f} kB")


if __name__ == "__main__":
    main()
