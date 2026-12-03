"""The registry and the command tree."""
import pytest

from rsed.cli import COMMANDS, build_parser
from rsed.registry import Registry

EXPECTED = {
    "models": [], "download-model": [], "infer": ["x.wav"],
    "data download": [], "data verify": [],
    "hazards list": [], "hazards select": [], "hazards extract": [],
    "build recipes": [], "build export": ["--recipe", "strix_3.2"], "build mixtures": [], "build features": ["--recipe", "strix_3.2"],
    "build heads": ["--recipe", "strix_3.2"], "build freeze": ["--recipe", "strix_3.2"],
    "build false-alarms": ["--recipe", "strix_3.2"], "build c-header": ["strix_3.2"],
    "real-life prepare": ["x.wav"], "real-life run": ["all"], "real-life eval": [], "real-life verdicts": [],
    "real-life video": ["cut"], "real-life split": ["slug"], "real-life board": ["all"],
    "review real-life": [], "review false-alarms": [], "review training": [],
}


def test_registry_add_get_and_errors():
    r = Registry("thing")

    @r.register("a")
    class A:
        pass

    assert r.get("a") is A and "a" in r and r.names() == ["a"]
    with pytest.raises(ValueError):
        r.add("a", object())
    with pytest.raises(KeyError, match="available: a"):
        r.get("b")


def test_cli_exposes_every_command():
    assert set(COMMANDS.names()) == set(EXPECTED)
    ap = build_parser()
    for path, extra in EXPECTED.items():  # every path parses to its own command's run()
        args = ap.parse_args(path.split() + extra)
        assert args.func.__self__.path == tuple(path.split())
