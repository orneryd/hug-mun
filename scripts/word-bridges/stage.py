"""Keep the first witness from each of three segments for a two-witness lookup."""

import json
import sys
from pathlib import Path

from page import Reader


def trim(witnesses, groups):
    seen = {}
    for i, j in witnesses:
        seen.setdefault(groups[i], [i, j])
        if len(seen) == 3:
            break
    return list(seen.values())


def run(s, out):
    dest = out / "stage"
    dest.mkdir()
    for file in sorted((out / "pairs").glob("*.json")):
        r = Reader(s / "chain-reader-v1/final/chains", file.stem)
        groups = [r.episode[x] for x in r.keys]
        rows = []
        data = json.loads(file.read_text())
        for term, choices in data["paired"].items():
            for word, weight, examples in choices:
                ids = [i for i, j in trim(examples, groups) if i == j]
                assert all(r.replies[p] for p in ids) and len(ids) >= 2
                rows.append([term, word, weight, ids])
        (dest / file.name).write_text(
            json.dumps({"rows": rows, "replies": r.replies}, separators=(",", ":"))
        )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
