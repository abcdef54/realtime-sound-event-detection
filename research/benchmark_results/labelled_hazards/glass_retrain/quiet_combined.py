"""Compare the combined Hospital candidates with Strix 3.7 Quiet on identical inputs."""
import json

from combined import detector
from fit import HERE
from quiet_transfer import GAIN, compare
from rsed.detector.head import LinearHead


def main():
    reference = json.loads((HERE / "quiet_transfer.json").read_text())
    hospital = json.loads((HERE / "combined.json").read_text())["arms"]
    n1 = LinearHead.load(GAIN / "N1_0_gain.npz")
    report = {}
    for tag, glass, normal in (("legacy_B_N1", "B", n1), ("legacy_B", "B", None),
                               ("previous_N_all", "N", None)):
        print(tag, flush=True)
        result = compare(detector("legacy", glass), normal, hospital[tag]["2"], intervals=True)
        for key in ("mixtures", "calibration", "sins_test", "extra", "release", "current"):
            assert result[key]["arms"]["quiet37"] == reference[key]["arms"]["quiet37"]
        report[tag] = result
    (GAIN / "quiet_combined.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
