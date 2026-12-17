"""Two-bin Fourier detector. One measurement per quarter second, no learned weights."""
import numpy as np
from rsed.sdk import Detection, Prediction, WindowScores, check_cancelled


class TonePair:
    def __init__(self, info):
        self.info = info
        plan = info.windowing
        self.bins = [hz * plan.window_frames // info.audio.sample_rate for hz in (500, 1000)]

    def predict(self, audio, *, cancel=None):
        if audio.format != self.info.audio:
            raise ValueError("Expected 8 kHz mono PCM")
        rate = audio.sample_rate
        plan = self.info.windowing
        events, windows = [], []
        for offset in plan.starts(len(audio.samples)):
            check_cancelled(cancel)
            end = offset + plan.window_frames
            samples = audio.samples[offset:end, 0].astype(float) / 32768
            spectrum = 2 * np.abs(np.fft.rfft(samples)) / len(samples)
            values = tuple(float(spectrum[i]) for i in self.bins)
            window = WindowScores(offset / rate, end / rate, values, "bench")
            windows.append(window)
            for label, amplitude in zip(self.info.labels, values):
                if amplitude >= 0.4:
                    events.append(Detection(label, window.start_s, window.end_s, window.profile,
                                            window.end_s, amplitude, ("Amplitude >= 0.4",)))
        return Prediction(tuple(events), tuple(windows))

    def close(self):
        pass


def build(info):
    return TonePair(info)
