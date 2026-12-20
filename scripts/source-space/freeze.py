"""Save search winners without reading answers. Reproduce every control byte."""

import json
import sys
from pathlib import Path

from activity import run
from identity_slots_dates import verify
from vehicle_measures import anchored


def freeze(s, notes, prior, last, out):
    winners = {}

    def record(name, chosen):
        assert name not in winners
        winners[name] = {key: chosen[key] for key in ("Pair", "Flat")}

    run(s, notes, prior, last, out, session=anchored, observe=record)
    verify(notes, out, "seal.csv", "measure-paths")
    assert (out / "seal.csv").read_bytes() == (
        notes / "measure-paths/seal.csv"
    ).read_bytes()
    assert len(winners) == 2000
    (out / "winners.json").write_text(json.dumps(winners, separators=(",", ":")))


if __name__ == "__main__":
    freeze(*map(Path, sys.argv[1:]))
