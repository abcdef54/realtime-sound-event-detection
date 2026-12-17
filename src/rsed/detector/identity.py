"""Public identity and input contract for a frozen RSED bundle."""
from ..sdk import AudioFormat, Capability, DetectorInfo, TailPolicy, Windowing
from .detector import Detector
from .spec import SPEC_FILE, sha256


def bundle_info(det: Detector) -> DetectorInfo:
    spec = det.spec
    rate = 32000
    return DetectorInfo(
        id=det.bundle.name, version=spec.name.split()[-1], fingerprint=sha256(det.bundle / SPEC_FILE),
        labels=tuple(det.keys), profiles=tuple(spec.sites), audio=AudioFormat(rate),
        windowing=Windowing(round(rate * spec.window_seconds), round(rate * spec.hop_seconds), TailPolicy.ALIGN_END),
        score_kind="probability", capabilities=frozenset({Capability.WINDOW_SCORES, Capability.EVIDENCE,
                                                        Capability.STREAMING, Capability.EMBEDDED}),
    )
