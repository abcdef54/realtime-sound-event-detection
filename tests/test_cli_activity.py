"""The moving line of slow commands. It must never hide a question or reach a file."""
import io
import sys
import time

import pytest

from rsed.cli import COMMANDS, activity
from rsed.cli.activity import WORK, clock


class Terminal(io.StringIO):
    encoding = "utf-8"

    def isatty(self):
        return True

    def screen(self):
        rows = []
        for line in self.getvalue().split("\n"):
            row = ""
            for part in line.split("\r"):
                row = part + row[len(part):]
            rows.append(row.rstrip())
        return rows


def attach(monkeypatch):
    """Not a fixture, because pytest puts its own streams back after the setup."""
    shared = Terminal()
    monkeypatch.setenv("TERM", "xterm")
    monkeypatch.setattr(activity, "DELAY", 0)
    monkeypatch.setattr(sys, "stdout", shared)
    monkeypatch.setattr(sys, "stderr", shared)
    return shared


def until(terminal, text):
    end = time.monotonic() + 2
    while text not in terminal.getvalue():
        assert time.monotonic() < end, (text, terminal.getvalue())
        time.sleep(0.02)


def test_steps_and_results_stay_in_order(monkeypatch):
    terminal = attach(monkeypatch)
    with WORK.running("Preparing"):
        until(terminal, "Preparing 0:00")
        WORK("Read complete flash")
        WORK.percent(42)
        until(terminal, "Read complete flash 42% 0:00")
        WORK("Verify")
        until(terminal, "Verify 0:00")  # The percentage belongs to the previous step.
        print("done")
    assert sys.stdout is terminal and terminal.screen() == ["  · Read complete flash", "  · Verify", "done", ""]
    assert clock(98) == "1:38"


def test_a_question_stays_visible(monkeypatch):
    terminal = attach(monkeypatch)

    def answer(question):
        terminal.write(question)
        before = terminal.getvalue()
        time.sleep(0.35)
        assert terminal.getvalue() == before
        return "y"

    monkeypatch.setattr("builtins.input", answer)
    with WORK.running("Preparing"):
        until(terminal, "Preparing")
        assert WORK.ask("Continue? [y/N] ") == "y"
        count = terminal.getvalue().count("Preparing")
        end = time.monotonic() + 2
        while terminal.getvalue().count("Preparing") == count:
            assert time.monotonic() < end
            time.sleep(0.02)


def test_an_error_restores_the_terminal(monkeypatch):
    terminal = attach(monkeypatch)
    with pytest.raises(SystemExit), WORK.running("Working"):
        until(terminal, "Working")
        raise SystemExit("broken")
    assert sys.stderr is terminal and not WORK.on and terminal.screen() == [""]


def test_output_without_a_terminal_has_no_moving_line(capsys, monkeypatch):
    monkeypatch.setattr(activity, "DELAY", 0)
    with WORK.running("Working"):
        WORK("Read complete flash")
        WORK.percent(10)
        time.sleep(0.25)
    out = capsys.readouterr()
    assert out.out == "  · Read complete flash\n" and out.err == ""


def test_slow_commands_show_activity():
    quiet = {name for name, cls in COMMANDS.items() if not cls.working}
    # These answer at once, open their own screen or print their own progress.
    assert {name for name in quiet if name.split()[0] not in ("build", "data", "hazards", "review")} == {
        "tui", "language", "workspace", "models", "board backups", "real-life import-results", "real-life export-results"}


def test_reading_the_flash_reports_percentages(tmp_path):
    from rsed.deployment import jobs

    class Chip:
        def read_flash(self, offset, length, progress_fn=None):
            for done in range(0, length + 1 if progress_fn else 0, length // 4):
                progress_fn(done, length, offset)
                seen.append((tmp_path / "percent").read_text())
            return b"\xff" * length

    seen, chip = [], Chip()
    jobs.count_reads(chip, 2 << 20, tmp_path / "percent")
    # The partition table is read first. It must not show as a finished copy.
    assert len(chip.read_flash(0x8000, 4096)) == 4096 and not seen
    assert len(chip.read_flash(0, 1 << 20, None)) == 1 << 20 and seen == ["0", "12", "25", "37", "50"]
    chip.read_flash(0, 1 << 20)  # A part that is read again does not count back.
    chip.read_flash(1 << 20, 1 << 20)
    assert seen[5:] == ["50"] * 6 + ["62", "75", "87", "100"]


def test_percentages_reach_the_command(monkeypatch):
    from rsed import board
    from rsed.deployment import jobs

    class Progress:
        def __call__(self, value):
            seen.append(value)

        percent = __call__

    def run(action, port, watch):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as folder:
            step = Path(folder) / "step"
            step.write_text("1 Read complete flash")
            step.with_name("percent").write_text("100")
            watch(step)
            for expected in (2, 3):
                end = time.monotonic() + 2
                while len(seen) < expected and time.monotonic() < end:
                    time.sleep(0.02)
                step.write_text("2 Verify backup against board")
            time.sleep(0.25)
            watch(None)

    seen = []
    monkeypatch.setattr(jobs, "run", run)
    board._job("backup", "auto", Progress())
    assert seen == ["Read complete flash", 100, "Verify backup against board"]
