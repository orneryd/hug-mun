"""Second retrieval on the fictional observations and offline evidence measurement."""

import sys
from pathlib import Path

from action_dials import actions, rotate
from action_reach import graph_first
from action_score import measure, report_ranks
from bridge_reader import PRIOR, STUDY
from clauses import csv_rows
from inventory_reports import build
from measure import save
from reader import load
from source_bridges import ARMS, Index


def fiction(notes, base, windows, out):
    reports = csv_rows(notes / "temporal-agreement/reports.csv")
    original = load(base / "graph/fiction.json")[1]
    spans = {r["id"]: original[str(i)] for i, r in enumerate(reports, 1)}
    times = {r["id"]: int(r["received"]) for r in reports}
    counts = []
    with (out / "witness.jsonl").open("w") as checks:

        def rank(target, terms, idf, edges):
            _, old = report_ranks(target, terms, idf, edges)
            idx = Index({k: spans[k] for k in terms}, times)
            assert idx.terms == terms
            seed = [
                k
                for k, score in sorted(
                    zip(terms, old, strict=True), key=lambda a: -a[1]
                )
                if score
            ]
            parts = actions("", [row[2] for row in target])
            hits = idx.traverse(
                {"case": (parts, seed)},
                base / "probe",
                out / "fiction.log",
                max((times[k] for k in terms), default=0),
                checks,
            )
            strict, relaxed, _ = hits["case"]
            extra = list(dict.fromkeys(rotate(strict)))
            keys = list(dict.fromkeys(extra + seed))
            ranks = {k: len(keys) - i for i, k in enumerate(keys)}
            counts.append(
                {
                    "index": len(counts) + 1,
                    "available": len(terms),
                    "initial": len(seed),
                    "extra": len(keys) - len(seed),
                    "strict": sum(map(len, strict)),
                    "relaxed": sum(map(len, relaxed)),
                }
            )
            return old, [ranks.get(k, 0) for k in terms]

        build(notes, base, windows, out, rank=rank)
    assert len(counts) == 36
    save(out / "witness.csv", counts)


def evaluate(s, notes, base, packets, out):
    graph_first(notes, out, STUDY)
    measure(
        s,
        notes,
        base,
        packets,
        out,
        STUDY,
        PRIOR,
        "linked",
        ARMS,
        (("source", "loose"), ("source", "open")),
    )


if __name__ == "__main__":
    {"build": fiction, "score": evaluate}[sys.argv[1]](*map(Path, sys.argv[2:]))
