"""A frozen detector: its spec (JSON, versioned schema) and the files it needs, in one directory (a bundle).

    <bundle>/spec.json        DetectorSpec.to_json()
    <bundle>/<files>          the int8 feature model (.tflite), its metadata (.json) and the heads (.npz)

`spec.json` lists the sha256 of every file; `DetectorSpec.load` checks them, the schema version and that the spec is
complete (every hazard has thresholds at every site, sources point at existing heads, relabelling at existing
hazards). Nothing is copied from older specs: a spec holds only what the detector runs on.
Schema 2 heads read the whole feature vector. Schema 3 adds optional per-site early alerts.
Schema 4 adds a per-site logit shift for learned heads, before scoring and early alerts.
"""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping

from .decision import EarlyAlert, EvidenceFallback, HazardRule, KofN, Relabel
from .sources import ScoreSource

SCHEMA_VERSION = 4
EARLY_ALERT_SCHEMA_VERSION = 3
LEGACY_SCHEMA_VERSION = 2
SPEC_FILE = "spec.json"


def sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


@dataclass(frozen=True)
class HazardSpec:
    key: str
    source: ScoreSource
    rule: KofN

    def to_json(self) -> dict:
        return {"key": self.key, "source": self.source.to_json(), "rule": [self.rule.k, self.rule.n]}

    @classmethod
    def from_json(cls, d: Mapping) -> "HazardSpec":
        return cls(d["key"], ScoreSource.from_json(d["source"]), KofN(*d["rule"]))


@dataclass(frozen=True)
class Site:
    """Calibration for one kind of place: per hazard [primary, fallback] thresholds and source parameters."""
    name: str
    description: str
    thresholds: Mapping[str, tuple[float, float]]
    params: Mapping[str, Mapping] = field(default_factory=dict)

    early_alerts: Mapping[str, EarlyAlert] = field(default_factory=dict)

    def to_json(self) -> dict:
        out = {"description": self.description, "thresholds": {k: list(v) for k, v in self.thresholds.items()},
               "params": {k: dict(v) for k, v in self.params.items()}}
        if self.early_alerts:
            out["early_alerts"] = {k: {"threshold": r.threshold, "windows": r.windows, "weights": list(r.weights)}
                                   for k, r in self.early_alerts.items()}
        return out

    @classmethod
    def from_json(cls, name: str, d: Mapping) -> "Site":
        return cls(name, d["description"], {k: (float(v[0]), float(v[1])) for k, v in d["thresholds"].items()},
                   {k: dict(v) for k, v in d.get("params", {}).items()},
                   {k: EarlyAlert(float(v["threshold"]), int(v.get("windows", 0)), tuple(v.get("weights", (0, 0, 0))))
                    for k, v in d.get("early_alerts", {}).items()})


@dataclass(frozen=True)
class DetectorSpec:
    name: str
    backbone: str
    window_seconds: float
    hop_seconds: float
    feature_model: str  # file names inside the bundle
    feature_metadata: str
    heads: Mapping[str, str]  # head name -> file
    hazards: tuple[HazardSpec, ...]
    fallback: EvidenceFallback
    relabelling: tuple[Relabel, ...]
    sites: Mapping[str, Site]
    budget_per_hour: float  # per hazard, for the primary rule and for the fallback each
    info: Mapping[str, str] = field(default_factory=dict)  # free text: frozen, description, recipe
    files_sha256: Mapping[str, str] = field(default_factory=dict)

    # ------------------------------------------------------------------------------------------------ queries
    @property
    def keys(self) -> list[str]:
        return [h.key for h in self.hazards]

    def hazard(self, key: str) -> HazardSpec:
        return next(h for h in self.hazards if h.key == key)

    def rule(self, key: str) -> HazardRule:
        return HazardRule(self.hazard(key).rule, self.fallback)

    def label_map(self) -> dict[str, str]:
        """Labelled class -> hazard, for classes a hazard absorbed (e.g. fireworks -> explosion)."""
        return {c: h.key for h in self.hazards for c in h.source.merged_classes() if c != h.key}

    @property
    def files(self) -> list[str]:
        return [self.feature_model, self.feature_metadata, *self.heads.values()]

    def validate(self) -> None:
        keys = self.keys
        if len(set(keys)) != len(keys):
            raise ValueError(f"{self.name}: duplicate hazard keys {keys}")
        for h in self.hazards:
            missing = set(h.source.heads()) - set(self.heads)
            if missing:
                raise ValueError(f"{self.name}: hazard {h.key} reads unknown heads {sorted(missing)}")
        for r in self.relabelling:
            if r.rename not in keys or r.to not in keys:
                raise ValueError(f"{self.name}: relabelling {r} names an unknown hazard")
        for s in self.sites.values():
            if set(s.thresholds) != set(keys):
                raise ValueError(f"{self.name}: site {s.name} has thresholds for {sorted(s.thresholds)}, not {keys}")

            if set(s.early_alerts) - set(keys):
                raise ValueError(f"{self.name}: site {s.name} defines early alerts for unknown hazards")
            for key, params in s.params.items():
                if "logit_shift" in params:
                    value = params["logit_shift"]
                    if (key not in keys or not self.hazard(key).source.heads()
                            or type(value) not in (int, float) or not math.isfinite(value) or abs(value) > 3.4e38):
                        raise ValueError(f"{self.name}: invalid head logit shift for {s.name}/{key}")

    # --------------------------------------------------------------------------------------------- (de)serialise
    def to_json(self) -> dict:
        version = EARLY_ALERT_SCHEMA_VERSION if any(s.early_alerts for s in self.sites.values()) else LEGACY_SCHEMA_VERSION
        if any("logit_shift" in p for s in self.sites.values() for p in s.params.values()):
            version = SCHEMA_VERSION
        return {"schema_version": version, "name": self.name, "backbone": self.backbone,
                "window_seconds": self.window_seconds, "hop_seconds": self.hop_seconds,
                "feature_model": self.feature_model, "feature_metadata": self.feature_metadata, "heads": dict(self.heads),
                "hazards": [h.to_json() for h in self.hazards],
                "fallback": {"windows": self.fallback.windows, "weights": self.fallback.weights,
                             "values": self.fallback.values},
                "relabelling": [{"rename": r.rename, "to": r.to, "theta": r.theta} for r in self.relabelling],
                "sites": {n: s.to_json() for n, s in self.sites.items()},
                "budget_per_hour": self.budget_per_hour, "info": dict(self.info), "files_sha256": dict(self.files_sha256)}

    @classmethod
    def from_json(cls, d: Mapping) -> "DetectorSpec":
        if d.get("schema_version") not in (LEGACY_SCHEMA_VERSION, EARLY_ALERT_SCHEMA_VERSION, SCHEMA_VERSION):
            raise ValueError(f"unsupported spec schema {d.get('schema_version')}")
        if d["schema_version"] < SCHEMA_VERSION and any(
                "logit_shift" in p for s in d["sites"].values() for p in s.get("params", {}).values()):
            raise ValueError("head logit shifts require schema 4")
        if d["schema_version"] == LEGACY_SCHEMA_VERSION and any(
                "early_alerts" in s for s in d["sites"].values()):
            raise ValueError("site early alerts require schema 3")
        spec = cls(d["name"], d["backbone"], float(d["window_seconds"]), float(d["hop_seconds"]), d["feature_model"],
                   d["feature_metadata"], dict(d["heads"]), tuple(HazardSpec.from_json(h) for h in d["hazards"]),
                   EvidenceFallback(**d["fallback"]), tuple(Relabel(**r) for r in d["relabelling"]),
                   {n: Site.from_json(n, s) for n, s in d["sites"].items()}, float(d["budget_per_hour"]),
                   dict(d.get("info", {})), dict(d.get("files_sha256", {})))
        spec.validate()
        return spec

    def save(self, bundle: str | Path) -> Path:
        """Writes spec.json into `bundle` (the files must already be there); records their sha256."""
        bundle = Path(bundle)
        self.validate()
        sums = {f: sha256(bundle / f) for f in self.files}
        doc = {**self.to_json(), "files_sha256": sums}
        path = bundle / SPEC_FILE
        path.write_text(json.dumps(doc, indent=1) + "\n")
        return path

    @classmethod
    def load(cls, bundle: str | Path) -> "DetectorSpec":
        bundle = Path(bundle)
        spec = cls.from_json(json.loads((bundle / SPEC_FILE).read_text(encoding="utf-8")))
        for f in spec.files:
            want = spec.files_sha256.get(f)
            if want is None or sha256(bundle / f) != want:
                raise ValueError(f"{bundle / f}: missing or sha256 differs from {SPEC_FILE}")
        return spec
