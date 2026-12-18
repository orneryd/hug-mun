"""Keep expectations out of sentence parsing and gate evaluation."""

import sys
from collections import Counter
from itertools import product
from pathlib import Path

from clauses import csv_rows
from compound_actions import check, parse_parts, render, resolve
from measure import save
from reader import load


def grid():
    person = {"names": ["one", "two"], "lo": 0, "hi": 2}
    alt = {"names": ["other"], "lo": 5, "hi": 6}
    base = {
        "source": "t",
        "seq": 0,
        "lo": 2,
        "hi": 5,
        "actor": person,
        "verb": "opened",
        "day": 2,
        "allowed": True,
    }
    for flags, day, actor in product(
        product([True, False], repeat=7), [0, 1, 2, 3], [None, alt, alt | {"names": []}]
    ):
        inherit, same, adjacent, bounds, ok, prev, seq = flags
        x = base | {
            "seq": 1 if adjacent else 2,
            "source": "t" if same else "u",
            "lo": 7 if bounds else 4,
            "hi": 12,
            "allowed": ok,
            "actor": actor,
            "day": day,
        }
        yield {
            "item": x,
            "prev": base if prev else None,
            "sequence": seq,
            "inheritActor": inherit,
        }


def predict(notes, lab):
    cases = list(grid())
    rows = []
    for i, text in enumerate(load(notes / "inputs.json"), 1):
        parts = parse_parts(str(i), 1, text, 0, len(text))
        for arm in ["explicit", "inherit"]:
            acts, links, tests = resolve(parts, arm == "inherit")
            cases.extend(tests)
            rows.append(
                {
                    "id": i,
                    "arm": arm,
                    "events": "|".join(map(render, acts)),
                    "links": "|".join(links),
                }
            )
    check(cases)
    save(lab / "predictions.csv", rows)
    print("decisions", len(cases))


def quantities(s):
    return Counter(s.split("|")) if s else Counter()


def score(notes, lab):
    gold = {r["id"]: r for r in csv_rows(notes / "labels.csv")}
    rows = []
    for r in csv_rows(lab / "predictions.csv"):
        g = gold[r["id"]]
        a, b = quantities(r["events"]), quantities(g["events"])
        rows.append(
            r
            | {
                "expected": g["events"],
                "order": g["links"],
                "count": b.total(),
                "correct": (a & b).total(),
                "missing": (b - a).total(),
                "extra": (a - b).total(),
                "exact": int(r["events"] == g["events"] and r["links"] == g["links"]),
            }
        )
    assert len(rows) == len(gold) * 2 == 80
    save(notes / "controls.csv", rows)
    for arm in ("explicit", "inherit"):
        group = [r for r in rows if r["arm"] == arm]
        print(
            arm,
            {
                k: sum(r[k] for r in group)
                for k in ("count", "correct", "missing", "extra", "exact")
            },
            [r["id"] for r in group if not r["exact"]],
        )
    (notes / "compound.txt").write_bytes((lab / "build/compound.txt").read_bytes())


if __name__ == "__main__":
    {"predict": predict, "score": score}[sys.argv[1]](*map(Path, sys.argv[2:]))
