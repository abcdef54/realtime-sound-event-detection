"""Public CLI help and detector discovery. No downloads or inference required."""
import json
import shlex

import pytest

from rsed import __version__
from rsed.cli import COMMANDS, build_parser, main
from rsed.config import MODEL_SPECS
from rsed.detector import DEFAULT_BUNDLE, Detector, bundle_names, bundle_path


def test_help_examples_parse(capsys):
    parser = build_parser()
    paths = [name.split() for name in COMMANDS]
    groups = sorted({path[0] for path in paths if len(path) > 1})
    for path in [[], *[[name] for name in groups], *paths]:
        with pytest.raises(SystemExit) as exc:
            main([*path, "--help"])
        assert exc.value.code == 0
        text = capsys.readouterr().out
        examples = [line.strip() for line in text.splitlines() if line.startswith("  rsed ")]
        assert examples, path
        for example in examples:
            args = shlex.split(example)[1:]
            if args[-1] == "--help":
                with pytest.raises(SystemExit) as help_exit:
                    parser.parse_args(args)
                assert help_exit.value.code == 0
                capsys.readouterr()
            else:
                assert callable(parser.parse_args(args).func)


@pytest.mark.parametrize("path", [[], ["real-life"], ["build"]])
def test_bare_command_shows_help(path, capsys):
    with pytest.raises(SystemExit) as exc:
        main(path)
    assert exc.value.code == 0
    assert "Examples" in capsys.readouterr().out


def test_root_help_and_short_version(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--help"])
    assert exc.value.code == 0
    text = capsys.readouterr().out
    for term in ("ESP32-S3", DEFAULT_BUNDLE, "detectors", "backbones", "--version"):
        assert term in text
    with pytest.raises(SystemExit) as exc:
        main(["-V"])
    assert exc.value.code == 0
    assert capsys.readouterr().out.strip() == f"rsed {__version__}"


def test_detectors_match_installed_bundles(capsys, tmp_path, monkeypatch):
    monkeypatch.setenv("RSED_DETECTOR_DIR", str(tmp_path / "empty"))
    main(["detectors", "--json"])
    rows = json.loads(capsys.readouterr().out)
    assert [r["id"] for r in rows] == bundle_names()
    assert [r["id"] for r in rows if r["default"]] == [DEFAULT_BUNDLE]
    for row in rows:
        det = Detector.load(bundle_path(row["id"]))
        assert row["profiles"] == list(det.spec.sites)
        assert row["hazards"] == det.keys
        assert row["features"] == det.layout.width
        assert row["backbone"] == det.spec.backbone
    main(["detectors", DEFAULT_BUNDLE, "--json"])
    assert json.loads(capsys.readouterr().out) == next(r for r in rows if r["default"])


def test_detector_table_and_details(capsys):
    main(["detectors"])
    table = capsys.readouterr().out
    assert table.count("(default)") == 1
    assert any(DEFAULT_BUNDLE in line and "(default)" in line for line in table.splitlines())
    main(["detectors", "strix_3.7_quiet"])
    text = capsys.readouterr().out
    assert "home" in text and "hospital" not in text
    assert "glass_break" in text and "--model strix_3.7_quiet" in text


def test_backbones_are_separate(capsys):
    main(["models", "--json"])
    assert [row["id"] for row in json.loads(capsys.readouterr().out)] == list(MODEL_SPECS)
    main(["models"])
    lines = capsys.readouterr().out.splitlines()
    assert [line.split()[0] for line in lines] == list(MODEL_SPECS)
    for args in (["detectors", "mn04"], ["real-life", "run", "clip", "--model", "mn04"],
                 ["infer", "clip.wav", "--model", DEFAULT_BUNDLE]):
        with pytest.raises(SystemExit) as exc:
            main(args)
        assert exc.value.code == 2
