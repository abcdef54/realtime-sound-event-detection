"""Boards without PSRAM: the network engine in C, and the audio in small pieces."""
import importlib.util
import shutil
import struct
import sys
from pathlib import Path

import numpy as np
import pytest

from rsed.runtime.board import DetectBoard

ROOT = Path(__file__).parents[1]


class SmallBoard:
    """A board that runs on 10 ms blocks, as rsed_stream.c does. The features of a window tell its first and last sample."""

    def __init__(self):
        self.audio, self.out, self.decisions = [], b"", 0

    def reset_input_buffer(self):
        pass

    def write(self, request):
        assert request[:4] == b"RSRQ"
        command, n, flags = struct.unpack_from("<III", request, 4)
        payload = request[16:]
        if command == 1:
            self.out += b"RSIF" + struct.pack("<I", 17) + b"audio_piece 1600\n"
        elif command == 4:
            self.audio, self.decisions = [], 0
            self.out += b"RSOK"
        else:
            assert command == 5 and len(payload) == 2 * n and 0 < n <= 1600 and n % 320 == 0
            self.audio = (self.audio if flags != 1 else []) + np.frombuffer(payload, "<i2").tolist()
            done = len(self.audio) >= 64000 and len(self.audio) % 32000 == 0
            self.out += b"RSDT" + struct.pack("<I", done)
            if done:
                self.decisions += 1
                features = np.array([self.audio[-64000] % 100, self.audio[-1] % 100, self.decisions], np.int8)
                self.out += struct.pack("<4I4If", 1, 2, 3, 1, 0, 0, 0, 1, 0.5) + struct.pack("<I", 3) + features.tobytes()

    def read(self, n):
        data, self.out = self.out[:n], self.out[n:]
        return data

    timeout = 1


@pytest.mark.parametrize("chunks", [
    [32000] * 4,
    [32000, 32000, 500],                  # a short end
    [16000] * 7,                          # a window every half second after the first two seconds
    [500, 32000, 32000, 32000, 7],
    [7, 9],
])
def test_a_small_board_gives_the_windows_of_the_last_two_seconds(chunks):
    board = DetectBoard.__new__(DetectBoard)
    board.s = SmallBoard()
    pcm, end, windows = np.arange(sum(chunks), dtype=np.int16), 0, 0
    board.reset()
    for n in chunks:
        window = board.audio(pcm[end:end + n])
        end += n
        assert (window is not None) == (end >= 64000)
        if window:
            windows += 1  # The decisions continue when the audio starts again.
            assert window.features.tolist() == [pcm[end - 64000] % 100, pcm[end - 1] % 100, windows]


@pytest.mark.skipif(shutil.which("gcc") is None, reason="needs gcc")
def test_the_c_engine_equals_tensorflow_lite_micro(tmp_path):
    pytest.importorskip("tflite_micro")
    pytest.importorskip("ai_edge_litert")
    sys.path.insert(0, str(ROOT / "rsed_c/tests"))
    try:
        spec = importlib.util.spec_from_file_location("check_stream", ROOT / "rsed_c/tests/check_stream.py")
        script = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(script)
        assert script.check("tyto_3.6", list(script.samples()), 6, script.build(tmp_path, "-Werror"))
    finally:
        sys.path.remove(str(ROOT / "rsed_c/tests"))
