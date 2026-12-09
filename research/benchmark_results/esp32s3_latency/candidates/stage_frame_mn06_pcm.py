"""Generate native 16 kHz PCM and golden tensors for the staged frame_mn06 strong-head model."""

from pathlib import Path
import sys

import numpy as np
from tflite_micro import runtime
import torch

from rsed.audio import load_audio, to_int16
from rsed.config import FrontendConfig
from frame_mn06_frontend import frame_mel_16k

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "rsed_c/host"))
from gen_mel_tables import generate  # noqa: E402


def main():
    firmware = ROOT / "rsed_c/firmware"
    model = firmware / "models/frame_mn06_strong_int8.tflite"
    assert list(model.parent.glob("*.tflite")) == [model], "stage only the strong-head model first"
    pcm = to_int16(load_audio(ROOT / "data/ESC-50-master/audio/1-20133-A-39.wav", 16000)[:32000])
    assert pcm.shape == (32000,)
    torch.set_num_threads(1)
    mel = frame_mel_16k(pcm[None, :].astype(np.float32) / 32768)[..., None]
    it = runtime.Interpreter.from_bytes(model.read_bytes(), arena_size=16 * 1024 * 1024)
    detail = it.get_input_details(0)
    scale, zp = (detail["quantization_parameters"][name][0] for name in ("scales", "zero_points"))
    golden = np.clip(np.rint(mel / scale) + zp, -128, 127).astype(np.int8)
    it.set_input(golden, 0)
    it.invoke()
    output = it.get_output(0)
    assert output.shape == (1, 1, 50, 447)
    model.with_suffix(".in.bin").write_bytes(golden.tobytes())
    model.with_suffix(".out.bin").write_bytes(output.tobytes())
    (model.parent / "frame_mn06.pcm.bin").write_bytes(pcm.astype("<i2").tobytes())
    generate(FrontendConfig(sample_rate=16000, win_length=400, hop_size=160, n_fft=512, fmax=7000),
             firmware / "main/frame_mn06_mel_tables.h")


if __name__ == "__main__":
    main()
