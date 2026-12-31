"""Boards without PSRAM: the network engine in C, and the audio in small pieces."""
import hashlib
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


def test_each_chip_has_its_own_pins():
    from rsed.reallife.board_mic import wiring
    from rsed.runtime.board import MicSettings
    esp32 = dict(chip="esp32", pins="4-5 13-14 18-19 21-23 25-27 32-33", input_pins="34-36 39")
    for info in ({}, dict(chip="esp32s3", pins="1-18 21 38-42 47-48"), esp32):
        for source in ("i2s", "pdm"):
            assert MicSettings(source, **wiring(source, info)).problem(info) == ""
    s3 = MicSettings("i2s", clk=4, ws=5, din=6)
    assert s3.problem() == "" and s3.problem(esp32) == "Use GPIO 4-5, 13-14, 18-19, 21-23, 25-27, 32-33, 34-36, 39."
    assert MicSettings("i2s", clk=26, ws=25, din=34).problem(esp32) == ""  # Only the data pin can be an input.
    assert MicSettings("i2s", clk=34, ws=25, din=33).problem(esp32) == "Use GPIO 4-5, 13-14, 18-19, 21-23, 25-27, 32-33."
    assert "different" in MicSettings("pdm", clk=26, din=26).problem(esp32)
    assert "Use GPIO" in MicSettings(alert_pin=300).problem() and MicSettings(alert_pin=48).problem() == ""


# The spectra of the bundled sounds, two seconds at a time, computed by an ESP32-S3 with firmware 0.26.0
SPECTRA = {
    "glass_break": "3f02575ecc3b3b402f5959741bd792ceadf8af97e63dffbd487fd360dc45293a",
    "dog_bark": "02c172d7be05c7acfadeeaececfe2653e14f33bacf2513f8c56d61fdbcd3d7cd",
    "alarm": "5d88487178f553a134b8a9f13d633921b20eff97dfaa9ff7e3a9fd714d4e1acf",
}


@pytest.fixture(scope="module")
def engine(tmp_path_factory):
    """rsed_c/tests/check_stream.py and its library"""
    if shutil.which("gcc") is None:
        pytest.skip("needs gcc")
    sys.path.insert(0, str(ROOT / "rsed_c/tests"))
    try:
        spec = importlib.util.spec_from_file_location("check_stream", ROOT / "rsed_c/tests/check_stream.py")
        script = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(script)
        yield script, {layout: script.build(tmp_path_factory.mktemp(layout), layout, "-Werror") for layout in ("words", "vector")}
    finally:
        sys.path.remove(str(ROOT / "rsed_c/tests"))


def test_the_spectrum_equals_that_of_an_esp32_s3(engine):
    from rsed.audio import load_audio, to_int16
    from rsed.samples import SAMPLES
    script, libraries = engine
    spectrum = script.Spectrum(libraries["words"], 0.01795027032494545, 78)
    for name, expected in SPECTRA.items():
        pcm, found = to_int16(load_audio(SAMPLES[name], 32000)), hashlib.sha256()
        for start in range(0, len(pcm) - 64000 + 1, 32000):
            found.update(spectrum(pcm[start:start + 64000]).tobytes())
        assert found.hexdigest() == expected, name


@pytest.mark.parametrize("layout", ["words", "vector"])
def test_the_c_engine_equals_tensorflow_lite_micro(engine, layout):
    pytest.importorskip("tflite_micro")
    pytest.importorskip("ai_edge_litert")
    script, libraries = engine
    assert script.check("tyto_3.6", list(script.samples()), 6, libraries[layout], layout)


def test_the_converter_needs_no_kernels_for_its_tables():
    """The desktop app has no TensorFlow Lite Micro, so the converter computes the activation functions itself."""
    runtime = pytest.importorskip("tflite_micro.python.tflite_micro.runtime")
    network = pytest.importorskip("rsed.deployment.network")
    flatbuffers, schema = pytest.importorskip("flatbuffers"), network.schema
    raw = (ROOT / "src/rsed/resources/detectors/tyto_3.6/features_int8.tflite").read_bytes()
    model = network.Model(raw)
    wanted = [i for i, op in enumerate(model.operators) if model.code(op) in (network.OP.HARD_SWISH, network.OP.LOGISTIC)]
    assert len(wanted) == 29
    for index in wanted:
        part = schema.ModelT.InitFromPackedBuf(raw, 0)
        graph = part.subgraphs[0]
        op = graph.operators[index]
        ends = [graph.tensors[int(op.inputs[0])], graph.tensors[int(op.outputs[0])]]
        for tensor in ends:
            tensor.shape, tensor.shapeSignature = [1, 1, 1, 256], None
        op.inputs, op.outputs = [0], [1]
        graph.tensors, graph.operators, graph.inputs, graph.outputs, part.signatureDefs = ends, [op], [0], [1], None
        builder = flatbuffers.Builder(1 << 20)
        builder.Finish(part.Pack(builder), b"TFL3")
        kernel = runtime.Interpreter.from_bytes(bytes(builder.Output()), arena_size=1 << 18)
        kernel.set_input(np.arange(-128, 128, dtype=np.int8).reshape(1, 1, 1, 256), 0)
        kernel.invoke()
        assert np.array_equal(kernel.get_output(0).ravel().astype(np.int16) + 128, model.lookup(index))
