"""Compare rsed_c/core/rsed_stream.c with the full computation on each window, byte by byte.

    python rsed_c/tests/check_stream.py strix_4.0 [recording.npy ...] [--windows 40]

The full computation is rsed_spectrum_frame on two seconds of audio, then TensorFlow Lite Micro. The stream gets the same
audio in blocks of 10 ms. The script starts a new stream after a random number of blocks, as after a pause.
"""
import argparse
import ctypes
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_net import CORE, FLAGS, ROOT, Net, samples

BLOCK, HOP, WINDOW = 320, 32000, 64000


def build(folder, layout, *flags):
    library = Path(folder) / f"rsed_stream_{layout}.so"
    flags = *FLAGS[layout], *flags
    subprocess.run(["gcc", "-std=c99", "-O2", "-Wall", "-Wextra", "-shared", "-fPIC", "-ffp-contract=off", *flags,
                    "-o", library, *(CORE / f"rsed_{n}.c" for n in ("stream", "net", "spectrum")), "-lm"], check=True)
    c = ctypes.CDLL(str(library))
    c.rsed_net_output.restype = ctypes.POINTER(ctypes.c_int8)
    return c


class Stream(Net):
    def __init__(self, library, data):
        super().__init__(library, data)
        self.struct = ctypes.create_string_buffer(8192)
        assert library.rsed_stream_open(self.struct, self._p(self.file), self._p(self.rows), self._p(self.arena))

    def block(self, x):
        done = self.c.rsed_stream_block(self.struct, self._p(np.ascontiguousarray(x)))
        for block, guard in self.guards:
            assert np.array_equal(block[-64:], guard), "the engine wrote past its memory"
        return done


def input_scale(raw):
    from rsed.deployment import network
    header = network.convert(raw)[0]
    return np.frombuffer(header, "<f4", 1, 19 * 4 + 4)[0], np.frombuffer(header, "<i4", 1, 14 * 4)[0]


class Spectrum:
    """The input of the network for a whole clip, one frame at a time"""

    def __init__(self, library, scale, zero):
        self.c, self.tables = library, ctypes.create_string_buffer(2048)
        library.rsed_spectrum_open(self.tables, ctypes.c_float(scale), int(zero))

    def __call__(self, pcm):
        pcm, out = np.ascontiguousarray(pcm), np.empty((-(-len(pcm) // BLOCK), 128), np.uint8)
        for t, frame in enumerate(out):
            self.c.rsed_spectrum_frame(self.tables, Net._p(pcm), len(pcm), t, Net._p(frame))
        return (out ^ 128).astype(np.int8).T


def check(name, recordings, limit, library, layout):
    from rsed.deployment import network
    from tflite_micro.python.tflite_micro import runtime

    bundle = ROOT / "src/rsed/resources/detectors" / name
    raw = (bundle / "features_int8.tflite").read_bytes()
    reference = runtime.Interpreter.from_bytes(raw, arena_size=2 << 20)
    model = network.Model(raw)
    count = len(model.graph_outputs)
    stream, rng = Stream(library, network.convert(raw, layout)[0]), np.random.default_rng(0)
    spectrum, done, bad, streams = Spectrum(library, *input_scale(raw)), 0, 0, 0
    for pcm in recordings:
        at = 0
        while done < limit and at + WINDOW <= len(pcm):
            library.rsed_stream_reset(stream.struct)
            streams += 1
            stop = min(len(pcm), at + WINDOW + int(rng.integers(0, 8 * HOP)))
            for n, a in enumerate(range(at, stop - BLOCK + 1, BLOCK), 1):
                finished = stream.block(pcm[a:a + BLOCK])
                assert bool(finished) == (n >= 200 and n % 100 == 0)
                if not finished or done >= limit:
                    continue
                reference.set_input(spectrum(pcm[a + BLOCK - WINDOW:a + BLOCK]).reshape(1, 128, 200, 1), 0)
                reference.invoke()
                differ = [k for k, x in enumerate(stream.outputs(count)) if not np.array_equal(x, reference.get_output(k).ravel())]
                bad += bool(differ)
                if differ and bad < 4:
                    print(f"{name}: window {done}, block {n}, outputs {differ} differ")
                done += 1
            at = stop + int(rng.integers(0, 2000))
    print(f"{name}, {layout}: {done} windows in {streams} streams, {bad} different")
    return bad == 0 and done > 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("detector")
    parser.add_argument("recordings", nargs="*", type=Path)
    parser.add_argument("--windows", type=int, default=40)
    parser.add_argument("--layout", nargs="*", default=list(FLAGS), choices=list(FLAGS))
    parser.add_argument("--flags", nargs="*", default=[], help="more options for gcc, without the dash: g fsanitize=undefined")
    options = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        found = [np.load(p) for p in options.recordings] or list(samples())
        flags = ["-" + f for f in options.flags]
        sys.exit(not all([check(options.detector, found, options.windows, build(folder, layout, *flags), layout) for layout in options.layout]))
