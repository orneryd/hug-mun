"""Run the verified source and calendar readers with the feedback study's arms."""

import sys
from pathlib import Path

from clauses import csv_rows
from measure import sha
from recursive_reports import ARMS, READERS, STUDY
from report_answer_score import score as answers
from report_answers import infer
from report_dates import freeze
from span_score import score


def run(action, s, notes, lab):
    prior = notes / "temporal-event-spans"
    if action == "source":
        score(s, notes, lab, STUDY, ARMS, "reserve", ("neighbors", "recursive"))
        old = {
            (r["name"], r["arm"]): r
            for r in csv_rows(prior / "orders.csv")
            if r["arm"] in ARMS
        }
        for r in csv_rows(lab / "orders.csv"):
            if r["arm"] in ("hybrid", "reserve"):
                assert r == old.pop((r["name"], r["arm"]))
        assert not old
    elif action == "infer":
        cache = prior / "reader.csv"
        assert sha(cache) == next(
            r["sha256"]
            for r in csv_rows(prior / "answer-seal.csv")
            if r["file"] == cache.name
        )
        infer(s, notes, lab, STUDY, READERS, cache)
    elif action == "seal":
        freeze(s, notes, lab, STUDY, READERS)
        for filename in ("reader.csv", "answer-decisions.csv"):

            def baseline(folder, filename=filename):
                return [
                    {k: v for k, v in r.items() if k != "origin"}
                    for r in csv_rows(folder / filename)
                    if r["arm"] == "reserve"
                ]

            assert baseline(lab) == baseline(prior)
    elif action == "score":
        answers(s, notes, lab, STUDY, READERS)
    else:
        raise ValueError(action)


if __name__ == "__main__":
    run(sys.argv[1], *map(Path, sys.argv[2:]))
