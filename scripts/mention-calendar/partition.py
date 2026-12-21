"""Frozen unsupervised cuts, before seeing either questions or scoring keys."""

import json
import sys
from pathlib import Path

import numpy as np
from span_read import inputs
from window_pack import matrix


def segments(a, openings):
    if len(a) == 0:
        return []
    links = (a[:-1] * a[1:]).sum(axis=1)
    threshold = np.quantile(links, 0.25) if len(links) else 0
    cuts = [0]
    for i, score in enumerate(links, 1):
        valley = score <= threshold and score == min(links[max(i - 3, 0) : i + 2])
        if openings[i] or i - cuts[-1] >= 16 or (valley and i - cuts[-1] >= 3):
            cuts.append(i)
    return cuts


def prepare(s, notes, prior, out):
    (out / "calendar").mkdir()
    for key, docs, _, sim in inputs(s, notes):
        with np.load(matrix(s, key)) as data:
            vectors = data["a"][:-20]
        assert len(vectors) == len(docs)
        positions = list(docs)
        cuts = segments(vectors, [bool(d[1]) for d in docs.values()])
        fields = json.loads((prior / "typed" / (key + ".json")).read_text())
        days = []
        for j, (source, kind, value, role, mode, precision, *_) in enumerate(fields):
            if (
                kind == "date"
                and precision == "day"
                and mode == "statement"
                and role in ("occurred", "completed")
            ):
                days.append({"source": source, "day": value, "seq": j})
        (out / "calendar" / (key + ".json")).write_text(
            json.dumps({"keys": positions, "cuts": cuts, "claims": days})
        )


if __name__ == "__main__":
    prepare(*map(Path, sys.argv[1:]))
