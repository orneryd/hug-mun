"""Paired local reader with an independent cached Gemma evaluator, ordering pilot only."""

import json
import math
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

from clauses import csv_rows
from identity_slots_dates import verify
from layout_call import JUDGE, READER, invoke, server
from layout_judge import Evaluator, judge, rubrics
from measure import save, sha
from reader import digest, load
from source_inventory import STUDY


def answer(notes, out, replay, study=STUDY, count=12):
    verify(notes, out, "seal.csv", study)
    folder = out / "answers"
    folder.mkdir(exist_ok=True)
    rows = []
    with httpx.Client(
        base_url="http://127.0.0.1:19236", trust_env=False, timeout=360
    ) as c:
        alias = None if replay else server(c, READER)
        for row in csv_rows(out / "reader.csv"):
            h = row["request"]
            f = folder / (h + ".json")
            assert alias or f.exists()
            a = invoke(c, alias, folder, h, load(out / "pack" / (h + ".json")))
            rows.append(
                {
                    **row,
                    "sha": sha(f),
                    "input": a["input"],
                    "output": a["output"],
                    "finish": a["finish"],
                }
            )
            print(row["name"], row["arm"], a["finish"], flush=True)
    assert len(rows) == count
    save(out / "answers.csv", rows)


def grade(s, base, notes, out, replay, study=STUDY):
    assert sha(notes / study / "answers.csv") == sha(out / "answers.csv")
    env = judge.load(s / "beam-full-2026-12-17/upstream")
    folder = out / "judgments"
    folder.mkdir(exist_ok=True)
    calls = {}
    grades = []
    with httpx.Client(
        base_url="http://127.0.0.1:19236", trust_env=False, timeout=360
    ) as c:
        alias = None if replay else server(c, JUDGE)

        def evaluate(r):
            key = r["request"] + ".json"
            ans = out / "answers" / key
            req = load(out / "pack" / key)
            assert digest(req) == r["request"] and sha(ans) == r["sha"]
            scope, num = r["name"].rsplit("-", 1)
            cat, q = rubrics(s / "beam-full-2026-12-17/data", scope)[int(num) - 1]
            alt, other = rubrics(base / "corrected", scope)[int(num) - 1]
            assert cat == alt == "event_ordering" and q["rubric"] == other["rubric"]
            assert (
                q["question"]
                == other["question"]
                == json.loads(req["messages"][1]["content"])["question"]
            )
            model = Evaluator(c, alias, folder)
            raw = env["evaluate_event_ordering"](
                rubric=q["rubric"],
                llm_response=load(ans)["text"],
                probing_question=q["question"],
                model=model,
            )
            result = {
                "name": r["name"],
                "arm": r["arm"],
                "tau": raw["tau_norm"]
                if math.isfinite(raw["tau_norm"])
                else "undefined",
                "recall": raw["recall"],
                "items": raw["llm_judge_score"],
                "calls": len(model.calls),
                "trace": digest(model.calls),
            }
            print(r["name"], r["arm"], len(model.calls), flush=True)
            return result, model.calls

        with ThreadPoolExecutor(max_workers=4) as pool:
            for result, trace in pool.map(evaluate, csv_rows(out / "answers.csv")):
                grades.append(result)
                for r in trace:
                    calls[r["request"]] = r
    save(out / "grades.csv", grades)
    save(out / "judgments.csv", list(calls.values()))


if __name__ == "__main__":
    action = sys.argv[1]
    assert action in ("answer", "grade", "replay-answers", "replay-grades")
    func = answer if "answer" in action else grade
    func(*map(Path, sys.argv[2:]), action.startswith("replay"))
