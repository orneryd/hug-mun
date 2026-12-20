"""Post-lock citation and support audits. No labels enter retrieval."""

import sys
from functools import partial
from pathlib import Path

from clauses import csv_rows
from identity_slots_dates import verify
from joint_assignment import greedy
from measure import save, sha
from reader import load
from repeated_run import POLICE
from repeated_search import COMP, METHODS, PREV, STUDY
from role_match_score import evaluate, report_scores
from selective_open import STUDY as PACKETS
from timeline_axes import STUDY as AXES
from timeline_axes import keywords


def support(terms, cue, options, src, eligible=False, picks=None):
    def ok(k):
        lines = src.get(k, [])
        return any(
            (picks is None or [int(k[1:]), pos] in picks)
            and len(keywords(x[2]) & terms) >= 2
            and (not eligible or len(keywords(x[2]) & cue) >= 2)
            for pos, x in enumerate(lines)
        )

    return int(any(a and all(ok(k) for k in a) for a in options))


def trace(rows, cases, key, choices, bank, material, groups, ref, bits):
    if len(groups) != len(ref):
        return
    name, width = key.rsplit("_", 1)
    draft = cases[name]["lines"]
    n = len(ref)
    pairs = greedy(
        [[j for j in range(n) if bits[i * n + j] == "1"] for i in range(len(draft))]
    )
    for i, j in pairs.items():
        terms = keywords(ref[j])
        cue = keywords(draft[i])
        options = groups[j]

        supports = partial(support, terms, cue, options)
        row = {
            "name": name,
            "width": width,
            "line": i + 1,
            "full": supports(bank),
            "full_eligible": supports(bank, True),
            "shown_turns": supports({k: bank[k] for k in material}),
            "clips": supports(material),
            "clips_eligible": supports(material, True),
        }
        for m in METHODS:
            source = material if m.startswith("protected") else bank
            for limit in (1, 3):
                row[f"{m}_{limit}"] = supports(source, picks=choices[m][i + 1][:limit])
        rows.append(row)


def score(s, notes, base, axes, packets, out, actor):
    verify(notes, out, "seal.csv", STUDY)
    verify(notes, packets, "seal.csv", PACKETS)

    assert sha(axes / "cases.json") == next(
        r["sha256"]
        for r in csv_rows(notes / AXES / "seal.csv")
        if r["file"] == "cases.json"
    )
    cases = load(axes / "cases.json")
    expected = {
        (r["name"], int(r["width"]), int(r["limit"])): r
        for r in csv_rows(notes / PREV / "extra-ordering.csv")
        if r["method"] == "protected"
    }
    picks = load(out / "choices.json")
    verify(notes, actor, "protected-seal.csv", PREV)
    earlier = load(actor / "choices.json")
    for key, record in picks.items():
        assert record["protected"] == earlier[key]["protected"]
        record["hybrid"] = earlier[key]["hybrid"]
    trace_rows = []

    def collect(*args):
        trace(trace_rows, cases, *args)

    evaluate(
        s,
        notes,
        base,
        packets,
        out,
        picks,
        None,
        expected,
        METHODS,
        (*METHODS, "hybrid"),
        COMP,
        graph_methods=set(METHODS) - {"protected", "protected_fields"},
        audit=collect,
    )
    assert len(trace_rows) == 620
    for r in csv_rows(out / "summary.csv"):
        assert sum(
            x[r["method"] + "_" + r["limit"]]
            for x in trace_rows
            if x["width"] == r["width"]
        ) == int(r["linked"])
    save(out / "trace.csv", trace_rows)
    report_scores(notes, out, "reports-run.csv", POLICE)
    rows = []
    for a, b in zip(
        csv_rows(notes / STUDY / "controls.csv"),
        csv_rows(out / "decisions.csv"),
        strict=True,
    ):
        assert a["case"] == b["case"]
        rows.append(
            {
                **b,
                "expected": a["expected"],
                "correct": int(a["expected"] == b["choice"]),
            }
        )
    save(out / "controls-scored.csv", rows)
    for a, b in zip(
        csv_rows(notes / PREV / "extra-coverage.csv"),
        csv_rows(out / "coverage.csv"),
        strict=True,
    ):
        assert all(
            a[k] == b[k]
            for k in ("name", "status", "width", "refs", "protected", "hybrid")
        )


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
