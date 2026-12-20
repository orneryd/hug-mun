"""Audit the dependence of strict scores on source-reference decoding."""

import sys
from pathlib import Path

from literal import run

from pages import ARMS

if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]), study="revision-groups", methods=("outside", *ARMS))
