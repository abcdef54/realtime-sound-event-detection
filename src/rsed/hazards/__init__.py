"""The hazard event classes of the data, their example clips and the mixtures they are rendered into.

    classes    the registry: which datasets and labels give a hazard's clips, mixing levels, kind
    events     selecting example clips (FSD50K, ESC-50, AOB), split and de-duplicated
    mixtures   mixture / stream manifests, rendering, window tables (cache)
"""
from .classes import (FSD50K_EXCLUDE_ALWAYS, HAZARDS, Hazard, by_key, canonical_key, enabled_hazards,
                      validate_hazards)

__all__ = ["FSD50K_EXCLUDE_ALWAYS", "HAZARDS", "Hazard", "by_key", "canonical_key", "enabled_hazards", "validate_hazards"]
