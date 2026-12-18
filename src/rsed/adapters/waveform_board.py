"""Run the exact installed INT8 graph on Waveform v1 and compare raw outputs."""
import hashlib
from statistics import median
from time import perf_counter

import numpy as np

from .embedded import analyze, payload
from .external import WaveformDetector
from ..packages import discover


def installed(doc, info):
    return (info.get("standalone") == "1" and info.get("model_ok") == "1"
            and info.get("model_id") == doc["id"] and bool(doc.get("model"))
            and info.get("model_sha256") == doc["artifacts"][doc["model"]])


def compatible(doc, info):
    if info.get("standalone") == "1":
        return installed(doc, info) and info.get("usb_invoke") == "1"
    return info.get("waveform") == "1"


class BoardWaveform(WaveformDetector):
    def __init__(self, name, board):
        from ai_edge_litert.interpreter import Interpreter, OpResolverType
        self.board = board
        doc = discover()[0][name]
        data = payload(doc)
        if analyze(doc, data).state != "INT8":
            raise ValueError("Convert to INT8")
        info = self.identity = board.info()
        if not compatible(doc, info):
            if installed(doc, info):
                raise ValueError("Update the ESP32 on page 8 to enable USB testing.")
            if info.get("standalone") == "1":
                raise ValueError("Different model on ESP32. Flash the selected model on page 8.")
            raise ValueError("Waveform v1 firmware required. No model sent.")
        super().__init__(doc, data)
        self.reference = Interpreter(model_content=data, num_threads=1,
                                     experimental_op_resolver_type=OpResolverType.BUILTIN_REF)
        self.reference.allocate_tensors()
        self.source, = self.reference.get_input_details()
        self.target, = self.reference.get_output_details()
        if installed(doc, info):
            self.arena = int(info["arena"])
            self.invoke = self.infer
            return
        self._transfer(8, b"RSLD", data)
        board._expect(b"RSMD")
        self.arena = board._u32()
        if not self.arena:
            raise ValueError("TFLite Micro rejected the graph or ran out of arena memory")
        if board._read(32) != hashlib.sha256(data).digest():
            raise ValueError("Model checksum mismatch")
        self.invoke = self.infer

    def _transfer(self, cmd, magic, data):
        self.board._request(cmd, len(data))
        self.board._expect(magic)
        if self.board._u32() != len(data):
            raise ValueError("ESP32 rejected the tensor size")
        self.board.s.write_timeout = 30
        self.board.s.write(data)

    def infer(self, x):
        scale, zero = self.source["quantization"]
        samples = np.clip(np.rint(x / scale) + zero, -128, 127).astype(np.int8)
        self._transfer(9, b"RSIN", samples.tobytes())
        self.board._expect(b"RSOU")
        n = self.board._u32()
        if n != len(self.info.labels):
            raise ValueError("ESP32 inference failed or output size changed")
        self.times.append(self.board._u32() / 1000)
        values = np.frombuffer(self.board._read(n), dtype=np.int8).reshape(1, n)
        self.reference.set_tensor(self.source["index"], samples)
        self.reference.invoke()
        ref = self.reference.get_tensor(self.target["index"])
        self.errors += int(np.count_nonzero(values != ref))
        scale, zero = self.target["quantization"]
        return (values.astype(np.float32) - zero) * scale

    def recording(self, pcm, slug, **kwargs):
        from ..recordings import SR
        self.times, self.errors = [], 0
        start = perf_counter()
        doc = super().recording(pcm, slug, **kwargs)
        elapsed = (perf_counter() - start) * 1000
        if not self.times:
            raise ValueError("Audio shorter than one complete window")
        chip = self.identity.get("chip", "esp32s3").upper().replace("ESP32", "ESP32-").rstrip("-")
        firmware = "Standalone INT8" if self.identity.get("standalone") == "1" else "Waveform v1"
        doc.update(hardware=chip, runtime=firmware + " + PC preprocessing")
        doc["performance"] = dict(elapsed_ms=elapsed, usb_replay_ms=elapsed, invoke_ms=median(self.times),
                                  max_step_ms=max(self.times), output_errors=self.errors,
                                  hop_ms=self.info.windowing.hop_frames * 1000 / self.info.audio.sample_rate,
                                  tensor_arena_bytes=self.arena, real_time_factor=elapsed * SR / (1000 * len(pcm)))
        return doc
