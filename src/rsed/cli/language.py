"""Choose the language of the command help and the app."""
from ..language import LANGUAGES, config_dir, save_language, saved_language
from .base import Command, command


@command
class Language(Command):
    path = ("language",)
    help = "Choose English or Vietnamese for the command help and the app"
    description = "Without a language, show the saved choice. Command names and results stay in English."
    examples = ("language", "language vi", "language en")

    def add_arguments(self, p):
        p.add_argument("lang", nargs="?", choices=tuple(LANGUAGES), help="Language to save: en or vi")

    def run(self, args):
        if args.lang:
            try:
                save_language(args.lang)
            except (OSError, ValueError) as exc:
                raise SystemExit(f"Cannot save the language in {config_dir()}: {exc}") from exc
        lang = args.lang or saved_language()
        print(f"{lang}  {LANGUAGES[lang]}")
