"""Matched local answer and event alignment. Content-addressed replay only by default."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

from bridge_judge import align_pair
from clauses import csv_rows
from identity_slots_dates import verify
from inventory_reader import answer
from layout_audit import compare
from layout_call import JUDGE, server
from layout_judge import judge
from measure import save, sha
from prewrite import STUDY


def read(notes, out, live):
    for case in ("police", "context"):
        n = len(csv_rows(out / case / "reader.csv"))
        answer(notes, out / case, not live, STUDY + "/" + case, n)
    answer(notes, out, not live, STUDY, 24)


def grade(s, notes, base, out, live):
    verify(notes, out, "seal.csv", STUDY)
    assert sha(out / "answers.csv") == sha(notes / STUDY / "answers.csv")
    env = judge.load(s / "beam-full-2026-12-17/upstream")
    tasks = [("", {**r, "group": "all"}) for r in csv_rows(out / "answers.csv")]
    folder = out / "judgments"
    folder.mkdir(exist_ok=True)
    grades = []
    traces = {}
    with httpx.Client(
        base_url="http://127.0.0.1:19236", trust_env=False, timeout=360
    ) as c:
        model = server(c, JUDGE) if live else None

        def one(task):
            return align_pair(task, out, s, base, env, c, model, folder)

        with ThreadPoolExecutor(max_workers=4) as pool:
            for row, calls in pool.map(one, tasks):
                grades.append(row)
                for r in calls:
                    assert traces.setdefault(r["request"], r) == r
    assert len(grades) == 24
    save(out / "grades.csv", grades)
    save(out / "judgments.csv", list(traces.values()))
    cells = {(r["name"], r["arm"]): r for r in grades}
    names = sorted({k[0] for k in cells})
    assert len(names) == 12
    save(
        out / "reader-deltas.csv",
        [
            {
                "metric": m,
                **compare(
                    {k: (cells[k, "rank"][m], cells[k, "opening"][m]) for k in names}
                ),
            }
            for m in ("recall", "tau", "precision")
        ],
    )


if __name__ == "__main__":
    assert sys.argv[2] in ("live", "offline")
    {"read": read, "grade": grade}[sys.argv[1]](
        *map(Path, sys.argv[3:]), sys.argv[2] == "live"
    )
