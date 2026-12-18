"""Count unresolved year opportunities without inventing shared event IDs."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from clauses import csv_rows
from frame_dates import FULL, candidate, canonical, lookup, sparse
from frame_infer import sources
from frame_trial import decode
from measure import save
from reader import load


def audit(prior, ref, prev, n, lab):
    answers = lookup(prior, ref, prev, n, lab)
    partition = Counter()
    totals = Counter()
    for literal, num in Counter(sparse(prior, ref)).items():
        prediction = answers[literal]
        correct = canonical(literal)
        assert correct.startswith("--")
        reason = (
            "preserved"
            if correct == prediction
            else "year and date"
            if FULL.fullmatch(prediction)
            else "year without day"
            if prediction[:4].isdigit()
            else "other"
        )
        partition[reason] += 1
        totals[reason] += num
    save(
        n / "sparse-breakdown.csv",
        [
            {"result": k, "distinct": partition[k], "mentions": totals[k]}
            for k in sorted(partition)
        ],
    )
    dated = defaultdict(list)
    partial = []
    for scope, _, row, _, src in decode(sources(prior, ref), lab / "statements.csv"):
        if not row:
            continue
        literal = canonical(candidate(src["quote"]))
        signature = (scope, row["subject"], row["verb"], row["status"], literal[-5:])
        detail = tuple(tuple(row[k]) for k in ("items", "others", "places"))
        if literal.startswith("--"):
            partial.append((signature, src["turn"], detail))
        elif FULL.fullmatch(literal):
            dated[signature].append((src["turn"], detail))
    candidates = exact = 0
    for signature, t, d in partial:
        others = [detail for tick, detail in dated[signature] if tick != t]
        candidates += int(bool(others))
        exact += int(bool(any(d)) and d in others)
    print("year candidates", len(partial), candidates, exact)
    save(
        n / "years.csv",
        [
            {
                "sparse": len(partial),
                "another_turn": candidates,
                "same_details": exact,
                "verified_links_available": 0,
            }
        ],
    )
    findings = Counter()
    for r in load(lab / "panel.json"):
        for x in r["sides"]:
            reason = (
                "outside gate"
                if x["why"] != "ok"
                else "incomplete or no detail"
                if not x["complete"]
                else "no base candidate"
                if not x["candidates"]
                else "role mismatch"
                if not x["matches"]
                else "multiple turns"
                if not x["strict"]
                else "accepted"
            )
            findings[reason] += 1
    print(findings)
    save(
        n / "selection.csv",
        [{"reason": k, "sides": v} for k, v in sorted(findings.items())],
    )
    example = csv_rows(n / "tense-results.csv")
    assert [(r["shown"], r["clock"]) for r in example if r["clock"]] == [
        ("--03-04", "15:00"),
        ("2027-03-04", "15:00"),
        ("2027-03-04", "15:00"),
        ("2027-03-04", "15:12"),
    ]


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
