"""Re-extract normal-head training features at -6, 0 and +6 dB, in that order."""
import argparse
import csv
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import soundfile as sf

from extract import HERE, OUT, detector, features, segment
from normal_pairs import WORK, jobs, waveforms
from rsed.audio import to_int16
from rsed.hazards.mixtures import SR
from rsed.reallife.run import int8_stream

GAIN = 10 ** (6 / 20)


def variants(x):
    """Apply gain before PCM conversion, with a smooth knee on boosted peaks only."""
    loud = x * GAIN
    peaks = np.abs(loud) > .9
    loud[peaks] = np.sign(loud[peaks]) * (.9 + .0999 * np.tanh((np.abs(loud[peaks]) - .9) / .0999))
    quiet = x / GAIN
    assert np.max(np.abs(loud)) < 1 and np.max(np.abs(quiet)) < 1
    return quiet, x, loud


def levels(triplet):
    rms = np.array([np.linalg.norm(to_int16(x).astype(np.float64)) for x in triplet])
    assert 0 < rms[0] < rms[1] < rms[2]
    return 20 * np.log10(rms[[0, 2]] / rms[1])


def manual(r):
    versions = variants(segment(r))
    return np.stack([features(x) for x in versions]), levels(versions)


def paired(job):
    versions = [variants(x) for x in waveforms(job)]
    pcm = to_int16(np.concatenate([v for group in versions for v in group]))
    d = detector()
    x = d.features(*int8_stream(d, pcm, [i * 2 * SR for i in range(12)])).x
    return x.reshape(4, 3, 221), np.stack([levels(v) for v in versions])


def quiet_examples(seed):
    # Flat and pink stationary noise with a range of low RMS levels, plus one exact zero.
    rng = np.random.default_rng(seed)
    samples = [np.zeros(2 * SR, np.float32)]
    for db in range(-90, -49, 5):
        for pink in (False, True):
            for _ in range(4):
                x = rng.normal(size=2 * SR)
                if pink:
                    bins = np.fft.rfft(x)
                    bins[0] = 0
                    bins[1:] /= np.sqrt(np.arange(1, len(bins)))
                    x = np.fft.irfft(bins)
                samples.append((x * (10 ** (db / 20) / np.std(x))).astype(np.float32))
    # Keep the single zero at constant weight when flattening the three levels.
    pcm = to_int16(np.concatenate([v for x in samples for v in variants(x)]))
    d = detector()
    x = d.features(*int8_stream(d, pcm, list(range(0, len(pcm), 2 * SR)))).x
    return x.reshape(len(samples), 3, 221)


def export_labels(rows, ids):
    """Write only the user's training intervals for local listening, outside version control."""
    folder = WORK / "gain" / "audio"
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "index.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["segment_id", "source", "start", "end", "quieter", "original", "louder"])
        for i in ids:
            r = rows[i]
            files = []
            for tag, y in zip(("minus6", "original", "plus6"), variants(segment(r)), strict=True):
                path = folder / f"{i:04d}_{tag}.wav"
                pcm = to_int16(y)
                sf.write(path, pcm, SR, subtype="PCM_16")
                actual, rate = sf.read(path, dtype="int16")
                assert rate == SR and np.array_equal(pcm, actual)
                files.append(path.name)
            writer.writerow([i, r["fname"], r["start"], r["end"], *files])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--export-labels", action="store_true", help="Only export listening WAVs and an index")
    args = parser.parse_args()
    with (HERE / "segments.csv").open() as f:
        rows = list(csv.DictReader(f))
    ids = [i for i, r in enumerate(rows) if r["label"] == "normal" and r["split"] == "train"]
    if args.export_labels:
        return export_labels(rows, ids)
    draws, _ = jobs()
    with ProcessPoolExecutor(max_workers=5) as pool:
        labelled, db = zip(*pool.map(manual, [rows[i] for i in ids]))
        with np.load(OUT / "extra.npz") as z:
            mask = np.isin(z["ids"], ids)
            assert np.array_equal(z["ids"][mask], np.repeat(ids, [a.shape[1] for a in labelled]))
            labelled = np.concatenate(labelled, axis=1).transpose(1, 0, 2)
            np.testing.assert_array_equal(labelled[:, 1], z["x"][mask])
        print("Labelled originals match", labelled.shape, flush=True)
        pairs, gains = [], []
        for x, g in pool.map(paired, draws, chunksize=3):
            pairs.append(x)
            gains.append(g)
            if len(pairs) % 100 == 0:
                print("Pairs", len(pairs), flush=True)
    pairs = np.stack(pairs)
    with np.load(WORK / "pairs.npz") as z:
        np.testing.assert_array_equal(pairs[:, :, 1], z["x"])
    noise = np.stack([quiet_examples(s) for s in range(3)])
    assert (noise[:, 0] == noise[0, 0, 0]).all()
    summary = {}
    for key, values in (("labels", np.stack(db)), ("background", np.stack(gains)[:, ::2].reshape(-1, 2)),
                        ("event", np.stack(gains)[:, 1::2].reshape(-1, 2))):
        summary[key] = dict(samples=len(values), min_median_max_db=np.percentile(values, [0, 50, 100], axis=0)
                            .round(4).tolist())
    print(summary)
    np.savez(WORK / "gain.npz", labels=labelled, pairs=pairs, noise=noise, levels=json.dumps(summary))


if __name__ == "__main__":
    main()
