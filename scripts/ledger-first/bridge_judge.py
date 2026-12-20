"""Local event alignment only, with exact checks on the earlier 16 pilot outputs."""

import json
import math
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

from bridge_reader import PRIOR, STUDY
from clauses import csv_rows
from identity_slots_dates import verify
from layout_audit import compare
from layout_call import JUDGE, server
from layout_judge import Evaluator, judge, rubrics
from measure import save, sha
from reader import digest, load


def grade(s, notes, base, out, mode):
    assert mode in ("check", "offline", "live")
    prior = {(r["name"], r["arm"]): r for r in csv_rows(notes / PRIOR / "grades.csv")}
    phases = ["pair"] if mode == "check" else ["pair", "source"]
    env = judge.load(s / "beam-full-2026-12-17/upstream")
    tasks = []
    for phase in phases:
        lab = out / phase
        verify(notes, lab, "seal.csv", STUDY + "/" + phase)
        assert sha(lab / "answers.csv") == sha(notes / STUDY / phase / "answers.csv")
        for r in csv_rows(lab / "answers.csv"):
            if mode != "check" or r["group"] == "pilot":
                tasks.append((phase, r))
    folder = out / "judgments"
    assert folder.is_dir()
    grades = []
    records = {}
    with httpx.Client(
        base_url="http://127.0.0.1:19236", trust_env=False, timeout=360
    ) as client:
        model = server(client, JUDGE) if mode == "live" else None

        def one(task):
            phase, r = task
            key = r["request"] + ".json"
            request = load(out / phase / "pack" / key)
            file = out / "answers" / key
            assert digest(request) == r["request"] and sha(file) == r["sha"]
            a = load(file)
            assert a["request"] == r["request"]
            scope, num = r["name"].rsplit("-", 1)
            cat, q = rubrics(s / "beam-full-2026-12-17/data", scope)[int(num) - 1]
            other, alt = rubrics(base / "corrected", scope)[int(num) - 1]
            assert cat == other == "event_ordering" and q["rubric"] == alt["rubric"]
            assert (
                q["question"]
                == alt["question"]
                == json.loads(request["messages"][1]["content"])["question"]
            )
            judge_model = Evaluator(client, model, folder)
            result = env["event_ordering_score"](
                reference_list=q["rubric"],
                system_list=a["text"].split("\n"),
                align_type="llm",
                llm=judge_model,
            )
            assert math.isfinite(result["tau_norm"]) and all(
                x["kind"] == "pair" for x in judge_model.calls
            )
            row = {
                "name": r["name"],
                "arm": r["arm"],
                "group": r["group"],
                "tau": result["tau_norm"],
                "recall": result["recall"],
                "precision": result["precision"],
                "calls": len(judge_model.calls),
                "trace": digest(judge_model.calls),
            }
            print(r["name"], r["arm"], row["calls"], flush=True)
            return row, judge_model.calls

        with ThreadPoolExecutor(max_workers=4) as pool:
            for result, calls in pool.map(one, tasks):
                k = result["name"], result["arm"]
                if k in prior:
                    old = prior.pop(k)
                    assert all(float(old[m]) == result[m] for m in ("tau", "recall"))
                grades.append(result)
                for r in calls:
                    assert records.setdefault(r["request"], r) == r
    assert not prior
    if mode == "check":
        assert len(grades) == 16
        return
    assert len(grades) == 72
    save(out / "grades.csv", grades)
    save(out / "judgments.csv", list(records.values()))
    summary = []
    for group in ("additional", "pilot", "all"):
        for metric in ("tau", "recall", "precision"):
            cells = {
                (r["name"], r["arm"]): r[metric]
                for r in grades
                if group in ("all", r["group"])
            }
            names = {k[0] for k in cells}
            assert len(names) == {"additional": 16, "pilot": 8, "all": 24}[group]
            for a, b in (
                ("expanded", "linked"),
                ("linked", "source"),
                ("expanded", "source"),
            ):
                pairs = {n: (cells[n, a], cells[n, b]) for n in sorted(names)}
                summary.append(
                    {
                        "group": group,
                        "metric": metric,
                        "before_arm": a,
                        "after_arm": b,
                        **compare(pairs),
                    }
                )
    save(out / "reader-deltas.csv", summary)


if __name__ == "__main__":
    grade(*map(Path, sys.argv[2:]), sys.argv[1])
