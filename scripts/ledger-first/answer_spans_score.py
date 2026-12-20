"""Inspect source-preserving windows after all six selections are locked."""

import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean

from answer_spans import ARMS, STUDY
from clauses import csv_rows
from intact import STUDY as PRIOR
from intact_reply_score import score
from intact_score import paired
from measure import save
from reader import load
from span_read import bag
from timeline_axes import keywords


def check(out):
    costs = defaultdict(set)
    counts = defaultdict(int)
    for r in csv_rows(out / "routing.csv"):
        costs[r["name"]].add((r["chars"], r["replies"]))
        counts[r["name"]] += 1
    assert len(counts) == 2000 and set(counts.values()) == {len(ARMS)}
    assert all(len(values) == 1 for values in costs.values())
    for path in (out / "pack").glob("*.json"):
        for case in load(path).values():
            old, extra = case["paired"]
            for m, (rows, spans) in case.items():
                assert rows == old
                for a, b in zip(extra, spans, strict=True):
                    assert a[:2] == b[:2]
                    if m not in ("wide_context", "wide_control"):
                        assert a[3] - a[2] == b[3] - b[2]
                if m == "wide_context":
                    assert [b[3] - b[2] for b in spans] == [
                        b[3] - b[2] for b in case["wide_control"][1]
                    ]


def run(s, notes, base, lab):
    out = lab / "replies"
    stats = defaultdict(dict)

    def record(name, m, version, q, target, replies, extra):
        if not target:
            return
        want = keywords(q)
        all_terms = set()
        disjoint = set()
        for _, a, lo, hi in extra:
            if a not in replies:
                continue
            text = replies[a][lo:hi]
            matches = target & bag(text)
            all_terms.update(matches)
            if not keywords(text) & want:
                disjoint.update(matches)
        stats[version, m, "all"][name] = len(all_terms) / len(target)
        stats[version, m, "disjoint"][name] = len(disjoint) / len(target)

    score(s, notes, base, lab, arms=ARMS, study=STUDY, observe=record)
    check(out)
    prior = [
        r
        for r in csv_rows(notes / PRIOR / "replies/terms.csv")
        if r["method"] == "paired"
    ]
    actual = [r for r in csv_rows(out / "terms.csv") if r["method"] == "paired"]
    assert prior == actual
    results = []
    for version in ("original", "corrected"):
        for a, b in (
            ("paired", "context"),
            ("typed", "context"),
            ("opening", "context"),
            ("wide_control", "wide_context"),
            ("paired", "wide_control"),
            ("context", "wide_context"),
        ):
            for metric in ("all", "disjoint"):
                before = stats[version, a, metric]
                after = stats[version, b, metric]
                assert before.keys() == after.keys() and len(before) == 281
                results.append(
                    {
                        "version": version,
                        "metric": metric,
                        "before_arm": a,
                        "after_arm": b,
                        "before": mean(before.values()),
                        "after": mean(after.values()),
                        **paired(
                            {name: (before[name], after[name]) for name in before}
                        ),
                    }
                )
    save(out / "attribution.csv", results)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
