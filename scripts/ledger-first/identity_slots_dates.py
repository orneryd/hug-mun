"""Unmask only after candidate choice. Compute date distances, never change picks."""

import sys
from pathlib import Path

from clauses import csv_rows
from event_year import alternatives, consensus, inspect
from event_year_trial import walk
from identity_slots_select import ARMS
from measure import save, sha
from recursive_reports import READERS, STUDY
from report_answers import prepare

STUDY_ID = "temporal-identity-check"


def verify(notes, lab, filename, study=STUDY_ID):
    assert sha(lab / filename) == sha(notes / study / filename)
    for r in csv_rows(lab / filename):
        assert sha(lab / r["file"]) == r["sha256"]


def dates(s, notes, prior, lab, arms=ARMS, study=STUDY_ID):
    verify(notes, lab, "seal.csv", study)
    choices = {(r["name"], r["arm"], r["side"]): r for r in csv_rows(lab / "picks.csv")}
    cases = []
    paths = {}
    for name, arm, bank, targets, _, _ in prepare(s, notes, prior, STUDY, READERS):
        side = [choices.pop((name, arm, k)) for k in "ab"]
        current = {}
        for method in arms:
            a, b = (int(x[method]) - 1 for x in side)
            stamps = []
            checked = []
            for i, t in zip((a, b), targets, strict=True):
                if i < 0 or len(bank[i]["dates"]) != 1:
                    stamps.append(None)
                    checked.append(False)
                else:
                    stamp = bank[i]["dates"][0]
                    status, _, _, _ = inspect(bank, i, t)
                    stamps.append(stamp)
                    checked.append(status == "accepted")
            if (a, b) not in current:
                current[a, b] = len(paths)
                paths[current[a, b]] = alternatives(*stamps) if a != b else []
            cases.append(
                (
                    {"name": name, "arm": arm, "method": method},
                    current[a, b],
                    all(checked),
                    all(x and x[0] for x in stamps),
                )
            )
    assert len(cases) == 400 * len(arms) and not choices
    values = walk(prior, lab, paths)
    results = []
    for meta, k, checked, full in cases:
        value = consensus(values[k])
        results.append(
            {
                **meta,
                "checked": value if checked and value is not None else "U",
                "mention": value if full and value is not None else "U",
                "conditional": value if value is not None else "U",
            }
        )
    save(lab / "answers.csv", results)
    save(
        lab / "answer-seal.csv",
        [
            {"file": f, "sha256": sha(lab / f)}
            for f in ("answers.csv", "chain.csv", "dated.csv", "arcs.csv")
        ],
    )


if __name__ == "__main__":
    dates(*map(Path, sys.argv[1:]))
