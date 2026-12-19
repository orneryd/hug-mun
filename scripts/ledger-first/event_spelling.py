"""Exploratory accent sensitivity in the specificity check only."""

import sys
import unicodedata
from pathlib import Path

from event_evidence import specific
from event_trial import run


def fold(text):
    return "".join(
        ch for ch in unicodedata.normalize("NFD", text) if not unicodedata.combining(ch)
    )


def folded(ref, span):
    return specific(fold(ref), fold(span))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]), match=folded)
