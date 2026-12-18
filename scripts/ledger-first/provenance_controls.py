"""Text-only predictions and separate scoring against the frozen development labels."""

import sys
from collections import Counter
from itertools import product
from pathlib import Path

from clauses import LIMIT, csv_rows
from measure import save
from provenance import Ledger, check, normalize, record
from reader import load

CLAIM = "the red bike was ready on Friday"


def story(text, middle, scope, bind=False):
    reports = [f"Mara saw that {text}.", middle]
    ledger = Ledger(scope, bind)
    a, b = [ledger.add(s) for s in reports]
    if not b["retract"]:
        reports.append(f"Mara retracts her observation that {text}.")
        ledger.add(reports[-1])
    chars = len("\n".join(reports))
    assert chars <= LIMIT
    status = ledger.surviving(a)
    repeated = normalize(text).casefold() in normalize(middle).casefold()
    return {
        "mode": b["mode"],
        "root": int(a["created"]),
        "link": int(bool(b["parent"])),
        "independent": int(b["independent"]),
        "withdrawn": int(bool(b["retract"])),
        "status": status,
        "aware": int(status == "keep"),
        "shared": 0,
        "turn": int(repeated and b["mode"] != "correction"),
        "chars": chars,
    }, ledger.cases


def grid():
    first = record("dialog", 1, "Ava observed that the gate was open.")
    for mode, flags, multiplicity in product(
        ["observation", "quotation", "summary", "report", "correction", "unknown"],
        product([True, False], repeat=6),
        [0, 1, 2],
    ):
        scope, claim, origin, time, safe, known = flags
        x = first | {
            "uid": "new",
            "mode": mode,
            "tick": 2 if time else 1,
            "scope": "dialog" if scope else "different",
            "claim": first["claim"] if claim else "other",
            "origin": ("ava" if origin else "jon") if known else "",
            "safe": safe,
        }
        yield {
            "item": x,
            "roots": [first | {"uid": str(k)} for k in range(multiplicity)],
        }


def predict(notes, lab):
    rows, tests = [], []
    for i, middle in enumerate(load(notes / "inputs.json"), 1):
        r, cases = story(CLAIM, middle, str(i))
        rows.append({"id": i, **r})
        tests.extend(cases)
    combos = list(grid())
    check(combos + tests)
    save(lab / "predictions.csv", rows)
    (notes / "provenance.txt").write_bytes((lab / "build/provenance.txt").read_bytes())
    print("grid", len(combos), "text decisions", len(tests))


def metrics(rows):
    for arm in ("shared", "turn", "aware"):
        yield {
            "arm": arm,
            "n": len(rows),
            "correct": sum(int(r[arm]) == int(r["expected"]) for r in rows),
            "false_keep": sum(int(r[arm]) > int(r["expected"]) for r in rows),
            "lost": sum(int(r[arm]) < int(r["expected"]) for r in rows),
        }


def score(notes, lab):
    rows = []
    for r, gold in zip(
        csv_rows(lab / "predictions.csv"), csv_rows(notes / "labels.csv"), strict=True
    ):
        assert r["id"] == gold["id"]
        rows.append(
            r
            | {
                "expected": gold["independent"],
                "expected_mode": gold["mode"],
                "expected_edit": gold["withdrawn"],
            }
        )
    assert len(rows) == 40
    save(notes / "controls.csv", rows)
    save(notes / "control-scores.csv", list(metrics(rows)))
    for k, v in [
        ("mode", "expected_mode"),
        ("withdrawn", "expected_edit"),
        ("independent", "expected"),
    ]:
        print(
            k, sum(r[k] == r[v] for r in rows), [r["id"] for r in rows if r[k] != r[v]]
        )
    print(Counter(r["status"] for r in rows))


if __name__ == "__main__":
    {"predict": predict, "score": score}[sys.argv[1]](*map(Path, sys.argv[2:]))
