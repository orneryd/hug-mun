"""Post hoc consistency check on literal number and unit pairs. No score edits."""

import re
import sys
from pathlib import Path

from measure import save
from reader import load

VALUE = re.compile(
    r"(?<![\w.,:/-])(\d+)\s+(days?|months?|weeks?|years?|hours?|minutes?)\b",
    re.IGNORECASE,
)


def values(text):
    return {(int(n), unit.lower().rstrip("s")) for n, unit in VALUE.findall(text)}


def review(base, overlay, notes):
    data = []
    for version, root in [("original", base / "data"), ("corrected", overlay)]:
        seen = 0
        comparable = 0
        for p in sorted(root.glob("*/rubrics.json")):
            for j, r in enumerate(load(p)["temporal_reasoning"], 1):
                seen += 1
                a = values(r["answer"])
                b = values(" ".join(r["rubric"]))
                if len(a) == len(b) == 1:
                    x, u = next(iter(a))
                    y, v = next(iter(b))
                    if u == v:
                        comparable += 1
                        if x != y:
                            data.append(
                                {
                                    "version": version,
                                    "name": f"{p.parent.name}-{j}",
                                    "unit": u,
                                    "answer": x,
                                    "criterion": y,
                                }
                            )
        assert seen == 200
        print(version, seen, comparable)
    save(notes / "review.csv", data)


if __name__ == "__main__":
    review(*map(Path, sys.argv[1:]))
