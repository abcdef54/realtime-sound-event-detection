"""Local listening / labelling apps: one HTTP server (review.server) and the static apps in its subfolders."""

from pathlib import Path

REVIEWS = Path("results/reviews")
ALARM_REVIEW = REVIEWS / "fsd50k_alarm_review.csv"
CRYING_REVIEW = REVIEWS / "fsd50k_crying_review.csv"
BACKGROUND_REVIEW = REVIEWS / "background_review.csv"


class MissingReview(FileNotFoundError):
    """An optional training recipe needs an explicit review file."""


def required_review(path: Path) -> Path:
    if not path.is_file():
        raise MissingReview(f"Training requires {path}. Supply your review CSV before building this detector.")
    return path
