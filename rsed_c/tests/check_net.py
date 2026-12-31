"""Compare rsed_c/core/rsed_net.c with TensorFlow Lite Micro on a stream of audio, byte by byte.

    python rsed_c/tests/check_net.py strix_4.0 [recording.npy ...] [--windows 40]

A recording is 16-bit audio at 32 kHz. Without one, the script uses the samples of the package.
"""
import argparse
import ctypes
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
CORE = ROOT / "rsed_c/core"
FRAMES, HOP = 200, 100


FLAGS = {"words": (), "vector": ("-DRSED_NET_VECTOR=1",)}  # the two layouts of rsed.deployment.network


def build(folder, layout, *flags):
    library = Path(folder) / f"rsed_net_{layout}.so"
    flags = *FLAGS[layout], *flags
    subprocess.run(["gcc", "-std=c99", "-O2", "-Wall", "-Wextra", "-shared", "-fPIC", *flags, "-o", library, CORE / "rsed_net.c"], check=True)
    c = ctypes.CDLL(str(library))
    c.rsed_net_output.restype = ctypes.POINTER(ctypes.c_int8)
    return c


class Net:
    """The C engine with guard bytes around its memory."""

    def __init__(self, library, data):
        self.c, self.struct = library, ctypes.create_string_buffer(1024)
        self.file = self._aligned(np.frombuffer(data, np.uint8))
        self.rows, self.arena = (self._aligned(np.random.default_rng(1).integers(0, 256, size + 64, dtype=np.uint8))
                                 for size in (library.rsed_net_rows_bytes(self._p(self.file)), library.rsed_net_arena_bytes(self._p(self.file))))
        self.guards = [(x, x[-64:].copy()) for x in (self.rows, self.arena)]
        assert library.rsed_net_open(self.struct, self._p(self.file), self._p(self.rows), self._p(self.arena))

    @staticmethod
    def _aligned(x):
        room = np.zeros(len(x) + 16, np.uint8)
        at = -room.ctypes.data % 16
        room[at:at + len(x)] = x
        return room[at:at + len(x)]

    @staticmethod
    def _p(x):
        return ctypes.c_void_p(x.ctypes.data)

    def frame(self, x):
        self.c.rsed_net_frame(self.struct, self._p(np.ascontiguousarray(x)))

    def start(self, first, second):
        self.c.rsed_net_start(self.struct)
        for x in (first, second):
            self.c.rsed_net_edge(self.struct, self._p(np.ascontiguousarray(x)))

    def finish(self, x):
        self.c.rsed_net_finish(self.struct, self._p(np.ascontiguousarray(x)))
        for block, guard in self.guards:
            assert np.array_equal(block[-64:], guard), "the engine wrote past its memory"

    def outputs(self, count):
        length = ctypes.c_int()
        result = []
        for k in range(count):
            p = self.c.rsed_net_output(self.struct, k, ctypes.byref(length))
            result.append(np.ctypeslib.as_array(p, (length.value,)).copy())
        return result


def windows_of(spectra):
    """The calls for one stream. `spectra[n]` is the input of window n as bytes, 128 x 200."""
    for n, x in enumerate(spectra):
        for t in range(0 if n == 0 else FRAMES - HOP - 1, FRAMES - 1):  # frame t of this window
            yield "frame", (x[:, t] if n == 0 or t > FRAMES - HOP - 1 else spectra[n][:, t],)
            if n == 0 and t == 1:
                yield "start", (x[:, 0], x[:, 1])
            if t == HOP + 1 and n + 1 < len(spectra):
                yield "start", (spectra[n + 1][:, 0], spectra[n + 1][:, 1])
        yield "finish", (x[:, FRAMES - 1],)


def check(name, recordings, limit, library, layout):
    from rsed.deployment import network
    from rsed.detector.features import FeatureLayout
    from rsed.runtime.mel import log_mel
    from tflite_micro.python.tflite_micro import runtime

    bundle = ROOT / "src/rsed/resources/detectors" / name
    raw = (bundle / "features_int8.tflite").read_bytes()
    features = FeatureLayout.load(bundle / "features.json")
    reference = runtime.Interpreter.from_bytes(raw, arena_size=2 << 20)
    count = len(network.Model(raw).graph_outputs)
    data, info = network.convert(raw, layout)
    net, done, bad = Net(library, data), 0, 0
    for pcm in recordings:
        starts = range(0, len(pcm) - 64000 + 1, 32000)
        if not starts or done >= limit:
            continue
        spectra = [features.quantise_input(np.asarray(log_mel(pcm[a:a + 64000]))).reshape(128, FRAMES).astype(np.int16) + 128 for a in starts][:limit - done]
        spectra = [x.astype(np.uint8) for x in spectra]
        library.rsed_net_reset(net.struct)
        n = 0
        for call, values in windows_of(spectra):
            getattr(net, call)(*values)
            if call != "finish":
                continue
            reference.set_input((spectra[n].astype(np.int16) - 128).astype(np.int8).reshape(1, 128, FRAMES, 1), 0)
            reference.invoke()
            differ = [k for k, x in enumerate(net.outputs(count)) if not np.array_equal(x, reference.get_output(k).ravel())]
            bad += bool(differ)
            if differ and bad < 4:
                print(f"{name}: window {n}, outputs {differ} differ")
            n += 1
            done += 1
    print(f"{name}, {layout}: {done} windows, {bad} different, arena {info['arena']:,}, rows {library.rsed_net_rows_bytes(net._p(net.file)):,}")
    return bad == 0 and done > 0


def samples():
    from rsed.audio import load_audio, to_int16

    for path in sorted((ROOT / "src/rsed/resources/samples").glob("*.mp3")):
        yield to_int16(load_audio(path))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("detector")
    parser.add_argument("recordings", nargs="*", type=Path)
    parser.add_argument("--windows", type=int, default=40)
    parser.add_argument("--layout", nargs="*", default=list(FLAGS), choices=list(FLAGS))
    parser.add_argument("--flags", nargs="*", default=[], help="more options for gcc, without the dash: g fsanitize=address")
    options = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        found = [np.load(p) for p in options.recordings] or list(samples())
        flags = ["-" + f for f in options.flags]
        sys.exit(not all([check(options.detector, found, options.windows, build(folder, layout, *flags), layout) for layout in options.layout]))
