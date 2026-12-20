"""Exploratory abstention rules on frozen responses. No reference input to decisions."""

import re
import sys
from collections import Counter
from pathlib import Path

from activity_fields import PATTERNS
from clauses import csv_rows
from dial_score import movement_counts
from endpoint_refs import fragments
from independent_search import terms
from measure import save
from parallel_search import structured
from source_reader import packets
from source_reader_score import read
from window_pack import questions


def distinct(asks, sources):
    return all((asks[i] & sources[i]) - asks[1 - i] - sources[1 - i] for i in range(2))


def supports(ask, events, sources):
    q, words, x = ask
    parts = fragments(q) or ("", "")
    queries = [
        set(terms(structured(words, x, k, True))) | set(terms(part))
        for k, part in zip("ab", parts, strict=True)
    ]
    passages = [set(terms(sources[str(e["turn"])])) if e else set() for e in events]
    return distinct(queries, passages)


def accepted(s, notes, lab, seal):
    answers = {
        (r["name"], r["arm"]): int(r["reply"]) if r["reply"].isdigit() else None
        for r in read(lab, seal)
    }
    asks = questions(s, notes)
    flags = {}
    reports = []
    for n, data, sources, control in packets(s, notes):
        number = answers[n, "linked"]
        same = number is not None and number == answers[n, "timeline"]
        if control:
            literal = next(
                (
                    i
                    for i, pattern in enumerate(PATTERNS, 1)
                    if re.fullmatch(pattern, data["maneuver"])
                ),
                0,
            )
            for cut in ("arrival", "final"):
                reports.append(
                    {
                        "report": n,
                        "cut": cut,
                        "agree": number if same else 0,
                        "literal": literal if literal == number else 0,
                    }
                )
            continue
        words = number is not None and supports(asks[n], data["timeline"], sources)
        flags[n] = {
            "agree": same,
            "words": words,
            "words_calendar": words and data["candidate_elapsed_days"] == number,
        }
    return flags, reports


def evaluate(s, notes, lab, seal):
    flags, reports = accepted(s, notes, lab, seal)
    assert len(flags) == 200 and len(reports) == 40
    save(
        lab / "filter-controls.csv",
        movement_counts(notes, reports, ["agree", "literal"]),
    )
    outcomes = csv_rows(lab / "outcomes.csv")
    result = []
    for view in ("original", "corrected-v1"):
        for mode in ("expanded", "strict"):
            subset = [r for r in outcomes if (r["view"], r["mode"]) == (view, mode)]
            for key in ("agree", "words", "words_calendar"):
                kept = [r for r in subset if flags[r["name"]][key]]
                counts = Counter(r["linked"] for r in kept)
                assert counts["right"] + counts["wrong"] == len(kept)
                result.append(
                    {
                        "view": view,
                        "mode": mode,
                        "policy": key,
                        "n": len(subset),
                        "right": counts["right"],
                        "wrong": counts["wrong"],
                        "withheld": len(subset) - len(kept),
                        "matched_right": sum(
                            r["match"] == "1" and r["linked"] == "right" for r in kept
                        ),
                    }
                )
    save(lab / "filter.csv", result)


if __name__ == "__main__":
    evaluate(*map(Path, sys.argv[1:]))
