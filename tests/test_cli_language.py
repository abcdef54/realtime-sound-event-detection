"""The saved language and the Vietnamese command help."""
import argparse
import json
import re
from importlib.util import find_spec

import pytest

from rsed.cli import build_parser, main
from rsed.cli.vietnamese import VI
from rsed.language import config_dir, saved_language


def texts(parser):
    yield parser.description
    yield from (group.title for group in parser._action_groups)
    for action in parser._actions:
        yield action.help
        if isinstance(action, argparse._SubParsersAction):
            yield from (choice.help for choice in action._choices_actions)
            for command in action.choices.values():
                yield from texts(command)


def test_every_help_text_has_a_translation():
    if not find_spec("torch"):
        pytest.skip("the options of the training commands need PyTorch")
    used = {text for text in texts(build_parser()) if text and text != argparse.SUPPRESS}
    assert used - set(VI) == set()  # Add the new text to rsed/cli/vietnamese.py.
    assert set(VI) - used == set()  # Remove the text that no command uses.


def test_translations_keep_placeholders_and_names():
    names = r"%\(\w+\)s|'rsed [^']+'|--[a-z][a-z-]+|<\w+>|\{.+\}"
    for english, vietnamese in VI.items():
        assert sorted(re.findall(names, english)) == sorted(re.findall(names, vietnamese)), english


def help_text(argv, capsys):
    with pytest.raises(SystemExit) as exc:
        main([*argv, "--help"])
    assert exc.value.code == 0
    return capsys.readouterr().out


def test_language_changes_help_and_keeps_command_names(capsys):
    assert "Detect sounds live from a microphone" in help_text([], capsys)
    main(["language", "vi"])
    assert capsys.readouterr().out == "vi  Tiếng Việt\n"
    text = help_text([], capsys)
    for term in ("cách dùng: rsed", "các lệnh:", "listen          Nghe trực tiếp bằng mic", "Ví dụ\n  rsed tui",
                 "Chạy 'rsed COMMAND --help'"):
        assert term in text
    text = help_text(["detect"], capsys)
    assert "--sample" in text and "(mặc định: strix_4.0)" in " ".join(text.split()) and "usage" not in text
    main(["language"])
    assert capsys.readouterr().out == "vi  Tiếng Việt\n"
    main(["language", "en"])
    capsys.readouterr()
    assert "usage: rsed" in help_text([], capsys)


def test_language_keeps_other_settings_and_reaches_the_app():
    from rsed.tui.preferences import LocalState
    LocalState(config_dir()).remember(volume=40, theme="graphite")
    main(["language", "vi"])
    prefs = LocalState(config_dir()).prefs
    assert (prefs.lang, prefs.volume, prefs.theme) == ("vi", 40, "graphite")


@pytest.mark.parametrize("content", ["{", "[]", '{"lang": ["vi"]}', '{"lang": "fr"}'])
def test_unreadable_settings_use_english(content):
    config_dir().mkdir(parents=True)
    path = config_dir() / "settings.json"
    path.write_text(content, encoding="utf-8")
    assert saved_language() == "en"
    if not isinstance(json.loads(content) if content != "{" else None, dict):
        with pytest.raises(SystemExit, match="Cannot save"):
            main(["language", "vi"])
        assert path.read_text(encoding="utf-8") == content
