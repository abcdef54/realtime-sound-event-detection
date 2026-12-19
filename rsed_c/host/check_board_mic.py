"""Test the I2S and PDM inputs of the detect firmware without a microphone.

    python rsed_c/host/check_board_mic.py --port /dev/ttyACM0

I2S1 plays a glass-break clip on the data pin and I2S0 records it. Disconnect any microphone first. For each input the
test compares the recorded audio with the clip, and the decisions that the board made while it listened with a USB
replay of the same recording. At the end it restores the settings and deletes the alerts that it caused.
"""
import argparse
import sys
import time
from contextlib import closing
from pathlib import Path

import numpy as np
import soxr

import rsed
from rsed.audio import load_audio, to_int16
from rsed.reallife.board_mic import forget_alerts
from rsed.runtime.board import BLOCK, DEFAULT_PORT, DetectBoard, MicSettings

SR = 32000


def i2s_frames(clip, right):
    """16-bit audio at a quarter of full scale, in the 32-bit slot of one channel."""
    silent = np.zeros_like(clip, np.int32)
    slot = clip.astype(np.int32) * 16384
    return np.stack((silent, slot) if right else (slot, silent), 1)


def pdm_frames(clip):
    """One bit per clock at 64 x 32 kHz from a second-order delta-sigma modulator, at half of full scale."""
    level = soxr.resample(clip / 65536, SR, 64 * SR)
    bits, first, second, out = np.empty(len(level), np.uint8), 0.0, 0.0, 0.0
    for i, value in enumerate(level.tolist()):
        first += value - out
        second = min(8.0, max(-8.0, second + first - out))
        out = 1.0 if second >= 0 else -1.0
        bits[i] = out > 0
    # The peripheral sends the highest bit of each little-endian word first.
    return np.packbits(bits).reshape(-1, 4)[:, ::-1].copy().view("<i4").reshape(-1, 2)


def listen(board, seconds):
    reply = board.live(restart=True)
    stream, block, audio, windows = reply.stream, reply.block, [], []
    # The decision about the last second arrives after its audio.
    while sum(map(len, audio)) < seconds * SR or len(windows) < seconds - 1:
        reply = board.live(len(windows), block, audio=True)
        if (reply.state, reply.stream, reply.block) != (1, stream, block):
            raise SystemExit("The board lost audio.")
        audio.append(reply.pcm)
        windows += reply.windows
        block += len(reply.pcm) // BLOCK
        time.sleep(0.05)
    return np.concatenate(audio)[:seconds * SR], windows[:seconds - 1]


def similarity(heard, clip, size=1024):
    """Mean coherence from 100 to 5000 Hz, where the test modulator adds no noise. 1 is the same signal.

    A PDM stream starts at any of its 64 bits per sample, so the recording can be late by a part of a sample."""
    length = 1 << 21
    product = np.fft.rfft(heard.astype(float), length) * np.conj(np.fft.rfft(clip.astype(float), length))
    delay = int(np.argmax(np.fft.irfft(product, length)[:len(heard) - SR]))
    heard, window = heard[delay:delay + len(clip)], np.hanning(size)
    a, b = (np.stack([np.fft.rfft(window * x[i:i + size]) for i in range(0, len(heard) - size, size // 2)])
            for x in (heard.astype(float), clip.astype(float)))
    power = (abs(a) ** 2).mean(0) * (abs(b) ** 2).mean(0)
    band = slice(100 * size // SR, 5000 * size // SR)
    return float((abs((a * b.conj()).mean(0)) ** 2 / power)[band].mean())


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--port", default=DEFAULT_PORT)
    parser.add_argument("--clk", type=int, default=4)
    parser.add_argument("--ws", type=int, default=5)
    parser.add_argument("--din", type=int, default=6)
    args = parser.parse_args()
    clip = to_int16(load_audio(Path(rsed.__file__).parent / "resources/samples/glass_break.mp3", SR))
    failed = False
    with closing(DetectBoard(args.port)) as board:
        if "mic" not in board.info():
            raise SystemExit("This firmware cannot use a microphone.")
        if board.info()["events"] != "0":
            raise SystemExit("The board holds alerts. Read them in the alert log of the app first (Ctrl+E).")
        before = board.settings()
        try:
            for source in ("i2s", "pdm"):
                for right in (False, True):
                    ws = args.ws if source == "i2s" else -1
                    board.apply(MicSettings(source, right, args.clk, ws, args.din, 12 if source == "i2s" else 0))
                    if not board.test_signal(i2s_frames(clip, right) if source == "i2s" else pdm_frames(clip)):
                        raise SystemExit("The board cannot play the test signal.")
                    heard, windows = listen(board, 24)
                    match = similarity(heard, clip)
                    replay = board.stream(heard)
                    same = len(replay) == len(windows) and all(
                        np.array_equal(a.features, b.features) and np.array_equal(a.fired, b.fired)
                        for a, b in zip(windows, replay))
                    alerts = sum(bool(w.onset.any()) for w in windows)
                    good = match > 0.99 and same and alerts > 0
                    failed |= not good
                    print(f"{'ok  ' if good else 'FAIL'} {source} {'right' if right else 'left':<5} coherence {match:.4f}, "
                          f"{len(windows)} windows {'equal' if same else 'DIFFER FROM'} the USB replay, {alerts} alerts", flush=True)
            info = board.info()
            print("lost hops", info["mic_dropped"], "· lost buffers", info["mic_overflows"])
            failed |= info["mic_dropped"] != "0" or info["mic_overflows"] != "0"
        finally:
            board.test_signal(np.empty((0, 2), np.int32))  # It would go on until a restart.
            board.apply(before)
            forget_alerts(board)
    sys.exit(failed)


if __name__ == "__main__":
    main()
