"""Private post-hoc sample, without questions, ranks or scoring fields."""

import gzip
import json
import sys
from pathlib import Path

from reader import digest, load


def sample(lab, root):
    candidates = []
    for path in sorted((lab / "stores").glob("*.json.gz")):
        scope = path.name.removesuffix(".json.gz")
        with gzip.open(path, "rt") as fp:
            for key, row in json.load(fp).items():
                if any(v[3] for v in row["values"]):
                    candidates.append((digest([scope, key]), scope, key, row))
    for token, scope, key, row in sorted(candidates)[:12]:
        t, offset = map(int, key[1:].split("."))
        with (root / "parsed" / (scope + ".jsonl")).open() as stream:
            clause = next(r for r in map(json.loads, stream) if "e" + r["key"] == key)
        text = dict(load(root / "inputs" / (scope + ".json")))[t][
            offset : clause["stop"]
        ]
        print(
            token[:12],
            row["participant"],
            "|",
            row["part"],
            "|",
            row["metrics"][0],
            "|",
            repr(text[:260]),
        )


if __name__ == "__main__":
    sample(*map(Path, sys.argv[1:]))
