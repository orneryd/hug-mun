"""Separate, authored statements and references. Feed no success labels to the model."""

import sys
from pathlib import Path

import httpx

from clauses import csv_rows
from client import DB
from frame_infer import infer
from measure import save
from reader import load
from shared_frame import Store, frame, specific


def run(n, lab):
    examples = load(n / "examples.json")
    inputs = [
        ("sample", str(i) + side, text, None)
        for i, pair in enumerate(examples, 1)
        for side, text in zip("SQ", pair[:2], strict=True)
    ]
    with httpx.Client(
        base_url="http://127.0.0.1:18782", trust_env=False, timeout=150
    ) as client:
        infer(client, inputs, lab, "examples")


def grade(n, lab):
    codes = {r["key"]: r["frame"] for r in csv_rows(lab / "examples.csv")}
    rows = []
    with DB(lab / "ledgerprobe", lab / "synthetic.log") as db:
        store = Store(db)
        for i, (s, q, gold) in enumerate(load(n / "examples.json"), 1):
            scope = "pair-" + str(i)
            x, why = frame(scope, s, codes[str(i) + "S"])
            y, reason = frame(scope, q, codes[str(i) + "Q"])
            if x:
                store.put([x | {"turn": 1, "uid": scope}])
            simple = bool(x and y and store.find(y, [1], False))
            strict = bool(x and y and store.find(y, [1], True))
            rows.append(
                {
                    "id": i,
                    "source": why,
                    "query": reason,
                    "complete": int(bool(y and specific(y))),
                    "statement_frame": codes[str(i) + "S"],
                    "question_frame": codes[str(i) + "Q"],
                    "loose": int(simple),
                    "strict": int(strict),
                    "expected": int(gold),
                }
            )
    save(n / "example-results.csv", rows)
    for arm in ("loose", "strict"):
        print(
            arm,
            "right",
            sum(r[arm] == r["expected"] for r in rows),
            "wrong links",
            sum(r[arm] > r["expected"] for r in rows),
            "misses",
            sum(r[arm] < r["expected"] for r in rows),
        )


if __name__ == "__main__":
    {"run": run, "grade": grade}[sys.argv[1]](*map(Path, sys.argv[2:]))
