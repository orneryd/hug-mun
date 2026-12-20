"""Check citation completeness and lost reply wording on the same frozen choices."""

import sys
from functools import lru_cache
from pathlib import Path
from statistics import mean

from clauses import csv_rows
from guided_events import STUDY as OLD
from guided_reply_score import coverage
from identity_slots_dates import verify
from intact import STUDY
from intact_replies import ARMS
from intact_score import paired
from measure import save, sha
from reader import load
from repeated_content import reference
from span_read import bag


def score(s, notes, base, lab, *, arms=ARMS, study=STUDY, observe=None):
    out = lab / "replies"
    verify(notes, out, "seal.csv", study + "/replies")
    assert sha(lab / "switch.csv") == sha(notes / STUDY / "switch.csv")
    timeline = {r["name"] for r in csv_rows(lab / "switch.csv") if int(r["timeline"])}
    corrected = lru_cache(1)(load)
    details = []

    def add(name, cat, docs, refs, visible, assistant, method, q, extra):
        scope = name.rsplit("-", 1)[0]
        question = q["question"]
        versions = corrected(base / "corrected" / scope / "rubrics.json")[cat]
        (alt,) = [r["rubric"] for r in versions if r["question"] == question]
        replies = {
            a: docs["u" + str(int(a[1:]) - 1)][3] for a in refs if a.startswith("a")
        }
        possible = set().union(*(bag(text) for text in replies.values())) - bag(
            question
        )
        seen = set().union(
            *(bag(replies[a][lo:hi]) for _, a, lo, hi in extra if a in replies)
        )
        row = {
            "name": name,
            "method": method,
            "complete": int(refs <= visible | assistant),
        }
        for key, rubric in (("original", q["rubric"]), ("corrected", alt)):
            target = reference(rubric) & possible
            if observe is not None:
                observe(name, method, key, question, target, replies, extra)
            row[key + "_available"] = len(target)
            row[key] = len(target & seen)
        details.append(row)

    roles = coverage(s, out, audit=add, methods=arms)
    assert len(details) == 289 * len(arms)
    prev = {
        r["name"]: r
        for r in csv_rows(notes / OLD / "replies/role-cases.csv")
        if r["method"] == "paired"
    }
    for r in roles:
        if r["method"] == "paired":
            assert prev[r["name"]] == {k: str(v) for k, v in r.items()}
        elif r["source"] == "valid":
            assert r["complete"] == int(prev[r["name"]]["complete"])
    save(out / "terms.csv", details)
    rows = {m: {r["name"]: r for r in details if r["method"] == m} for m in arms}
    results = []
    for m in arms:
        for metric in ("complete", "original", "corrected"):
            pairs = {}
            for name, baseline in rows["paired"].items():
                new = rows[m][name]
                n = baseline.get(metric + "_available", 1)
                if n:
                    pairs[name] = (baseline[metric] / n, new[metric] / n)
            results.append(
                {
                    "method": m,
                    "measure": metric,
                    "before": mean(a for a, b in pairs.values()),
                    "after": mean(b for a, b in pairs.values()),
                    **paired(pairs),
                }
            )
    save(out / "comparison.csv", results)
    summary = []
    for m in arms:
        mix = rows[m]
        assert all(
            v["complete"] >= rows["paired"][name]["complete"] for name, v in mix.items()
        )
        summary.append(
            {
                "method": m,
                "all_mixed": sum(r["complete"] for r in mix.values()),
                "switched_mixed": sum(
                    r["complete"] for name, r in mix.items() if name not in timeline
                ),
            }
        )
    save(out / "counts.csv", summary)


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
