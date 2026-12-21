"""Use the same whole-history bootstrap and both rubric readers after selection."""

import sys
from pathlib import Path

import score_exchange
from pick import ARMS, CONTROLS

if __name__ == "__main__":
    score_exchange.run(
        *map(Path, sys.argv[1:]),
        arms=ARMS,
        controls=CONTROLS,
        primary="peak",
        compare=tuple(a for a in ARMS if a != "peak"),
    )
