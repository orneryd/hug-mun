"""Compare sealed choices with existing evaluation keys and the frozen baseline."""

import sys
from pathlib import Path

from actor_context import METHODS, STUDY
from actor_context_extra import ARMS
from clauses import csv_rows
from identity_slots_dates import verify
from joint_assignment import greedy
from measure import save
from reader import load
from role_match_inputs import STUDY as PREV
from role_match_score import evaluate, report_scores
from selective_open import STUDY as PACKETS
from selective_open_witness import controls


def score(s, notes, base, packets, out, mode=None):
    assert mode in (None, Path("explore"), Path("protected"))
    methods = ARMS if mode else METHODS
    if mode == Path("protected"):
        verify(notes, out.parent, "exploratory-seal.csv", STUDY)
        verify(notes, out, "protected-seal.csv", STUDY)
        methods = (*ARMS, "protected")
    else:
        verify(notes, out, "exploratory-seal.csv" if mode else "seal.csv", STUDY)
    verify(notes, packets, "seal.csv", PACKETS)
    old = notes / PREV
    picks = load(out / "choices.json")
    expected = {
        (r["name"], int(r["width"]), int(r["limit"])): r
        for r in csv_rows(old / "ordering.csv")
        if r["method"] == "prior"
    }
    compare = tuple(("prior", k) for k in methods[1:]) + tuple(
        ("explicit", k) for k in methods[2:]
    )
    evaluate(
        s,
        notes,
        base,
        packets,
        out,
        picks,
        None,
        expected,
        methods,
        (*methods, "hybrid"),
        compare,
    )
    for a, b in zip(
        csv_rows(old / "coverage.csv"), csv_rows(out / "coverage.csv"), strict=True
    ):
        assert all(
            a[k] == b[k] for k in ("name", "status", "refs", "width", "prior", "hybrid")
        )
    report_scores(notes, out, "reports-run.csv", methods)
    if mode:
        return
    rows = []
    for r, b in zip(
        csv_rows(notes / STUDY / "controls.csv"),
        csv_rows(out / "transfers.csv"),
        strict=True,
    ):
        assert r["id"] == b["id"]
        kind = (
            ("hit" if b["hint"] else "withheld")
            if r["expected"] == b["hint"]
            else ("wrong" if b["hint"] else "miss")
        )
        rows.append({**b, "result": kind})
    save(out / "controls-scored.csv", rows)
    _, bits = controls(notes, packets)
    signals = {(r["key"], int(r["line"])): r for r in csv_rows(out / "signals.csv")}
    results = []
    for row in csv_rows(out / "ordering.csv"):
        if row["limit"] != "1" or row["method"] != "prior" or not int(row["eligible"]):
            continue
        name, n, count = row["name"], int(row["targets"]), int(row["lines"])
        key = name + "_" + row["width"]
        indices = greedy(
            [
                [j for j in range(n) if bits[name][i * n + j] == "1"]
                for i in range(count)
            ]
        )
        assert len(indices) == int(row["matched"])
        for i in indices:
            results.append(signals[key, i + 1])
    assert len(results) == 620
    save(out / "matched.csv", results)


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
