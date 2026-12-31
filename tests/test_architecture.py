"""The registry and the command tree."""
import pytest

from rsed import __version__
from rsed.cli import COMMANDS, build_parser
from rsed.registry import Registry

EXPECTED = {
    "tui": [], "language": [], "workspace": [], "benchmark": ["list"], "detect": ["clip.wav"], "detectors": [], "models": [], "download-model": [], "infer": ["x.wav"],
    "listen": [], "board info": [], "board list": [], "board install": ["strix_4.0"], "board backup": [], "board backups": [],
    "board restore": ["20261218T143239Z"], "board erase": [], "board mic": [], "board wifi": [], "board mqtt": [], "board alerts": [],
    "data download": [], "data verify": [],
    "hazards list": [], "hazards select": [], "hazards extract": [],
    "build recipes": [], "build export": ["--recipe", "strix_3.5"], "build mixtures": [], "build features": ["--recipe", "strix_3.5"],
    "build heads": ["--recipe", "strix_3.5"], "build freeze": ["--recipe", "strix_3.5"],
    "build false-alarms": ["--recipe", "strix_3.5"], "build c-header": ["strix_3.5"],
    "real-life prepare": ["x.wav"], "real-life run": ["all"], "real-life eval": [], "real-life verdicts": [],
    "real-life compare": ["strix_3.8", "strix_4.0"],
    "real-life report": ["clip"],
    "real-life import-results": ["clip", "predictions.json"],
    "real-life export-results": ["clip", "model_test.json", "--out", "events.csv"],
    "real-life video": [], "real-life split": ["slug"], "real-life board": ["all"],
    "review real-life": [], "review false-alarms": [], "review training": ["--hazard", "glass_break"],
    "review background": [],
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


def test_cli_version_without_command(capsys):
    with pytest.raises(SystemExit) as exc:
        build_parser().parse_args(["--version"])
    assert exc.value.code == 0
    captured = capsys.readouterr()
    assert captured.out == f"rsed {__version__}\n"
    assert captured.err == ""


def test_cli_exposes_every_command():
    assert set(COMMANDS.names()) == set(EXPECTED)
    ap = build_parser()
    for path, extra in EXPECTED.items():  # every path parses to its own command's run()
        argv = path.split() + extra
        args = ap.parse_args(argv)
        assert args.func.__self__.path == tuple(path.split())
        selected = build_parser(argv=argv).parse_args(argv)
        assert selected.func.__self__.path == args.func.__self__.path
        assert {k: v for k, v in vars(selected).items() if k != "func"} == {
            k: v for k, v in vars(args).items() if k != "func"}


def test_no_source_file_is_git_ignored():
    """Every source file is in git: an ignore pattern once hid src/rsed/build/ from a clean checkout."""
    import shutil
    import subprocess
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    if shutil.which("git") is None or not (root / ".git").exists():
        pytest.skip("not a git checkout")
    files = [str(p.relative_to(root)) for d in ("src", "rsed_c/core", "rsed_c/host", "rsed_c/tests", "tests")
             for p in (root / d).rglob("*") if p.suffix in (".py", ".c", ".h", ".cc", ".js", ".html", ".css")
             and "__pycache__" not in p.parts]
    out = subprocess.run(["git", "check-ignore", "--no-index", *files], cwd=root, capture_output=True, text=True)
    assert out.stdout.split() == []
