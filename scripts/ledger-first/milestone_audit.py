"""Check saved results and compute a separate, manually anchored diagnostic."""

import json
import subprocess
import sys
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

from clauses import csv_rows
from measure import save
from milestone import GATE
from reader import digest, load
from temporal_evaluate import CORRECTED, SCOPES, pickup

ARMS = ["rules", "milestones"]


def diagnostic(lab):
    items = load(lab / "bindings.json")
    goals = [
        item for item in items if item["hint"] and item["link"]["relation"] == "purpose"
    ]
    # Manually chosen development example. No selection enters the scored path.
    assert len(goals) == 1
    goal = goals[0]["link"]
    assert goals[0]["result"][1] is None
    (origin,) = [
        x["link"]
        for x in items
        if x["link"]["scope"] == "100K-02" and x["link"]["turn"] == 1
    ]
    pairs = [
        [origin, goal],
        [dict(origin, scope="other"), goal],
        [origin, dict(goal, mode="on")],
        [origin, dict(goal, disputed=True)],
    ]
    result = subprocess.run(
        ["lean", "--run", str(GATE.with_name("ConditionalMain.lean"))],
        text=True,
        capture_output=True,
        check=True,
        input=json.dumps(pairs) + "\n",
    )
    scenarios = json.loads(result.stdout)
    assert scenarios == [[21, 22], None, None, None]
    save(
        lab / "conditional.csv",
        [
            {
                "scope": origin["scope"],
                "from_turn": origin["turn"],
                "goal_turn": goal["turn"],
                "assumed_delay_days": i,
                "conditional_elapsed_days": v,
                "verified_start": 0,
            }
            for i, v in enumerate(scenarios[0])
        ],
    )


def audit(lab, prior, base, overlay):
    for filename, size in [("coverage.csv", 200), ("grades.csv", 22)]:
        rows = list(csv_rows(lab / filename))
        assert Counter(row["arm"] for row in rows) == {a: size for a in ARMS}
        assert {row["name"]: row for row in rows if row["arm"] == "rules"} == {
            row["name"]: row
            for row in csv_rows(prior / filename)
            if row["arm"] == "rules"
        }
    grades = {(row["arm"], row["name"]): row for row in csv_rows(lab / "grades.csv")}
    assert len(grades) == 44
    answers = set()
    judgments = set()
    for name, arm, data in pickup(lab, ARMS):
        row = grades[arm, name]
        packet = data["evidence"]
        assert digest(packet) == row["packet"] and len(packet) <= 16000
        answers.add(digest(data))
        answer = load(lab / "answers" / (digest(data) + ".json"))
        assert (
            digest(answer["text"]) == row["answer_hash"] and answer["finish"] == "stop"
        )
        scope, j = name.rsplit("-", 1)
        keys = set()
        for label, path in (("original", base / "data"), ("corrected", overlay)):
            q = load(path / scope / "rubrics.json")["temporal_reasoning"][int(j) - 1]
            assert q["question"] == data["question"]
            task = {
                "question": data["question"],
                "reference": q["answer"],
                "rubric": q["rubric"],
                "response": answer["text"],
            }
            key = digest(task)
            keys.add(key)
            judgments.add(key)
            judge = load(lab / "grades" / (key + ".json"))
            assert judge["finish"] == "stop" and float(row[label]) == judge["credit"]
        assert (len(keys) == 2) == (name in CORRECTED)
    for stage, hashes in [("answers", answers), ("grades", judgments)]:
        fresh = sum(not (prior / stage / (key + ".json")).exists() for key in hashes)
        print(stage, len(hashes), "new", fresh)
    exposure = list(csv_rows(lab / "exposure.csv"))
    for group in [
        exposure,
        [r for r in exposure if r["name"].rsplit("-", 1)[0] in SCOPES],
    ]:
        print(
            len(group),
            {
                k: sum(int(r[k]) for r in group)
                for k in ("changed", "turns_changed", "stated", "inferred", "unknown")
            },
        )
    for name in sorted({n for a, n in grades}):
        a, b = (grades[arm, name] for arm in ARMS)
        if any(a[k] != b[k] for k in ["original", "corrected"]):
            print(name, [(a[k], b[k]) for k in ["original", "corrected"]])


def inspect_reference(lab, base):
    # Post hoc consistency check only. Never edit the evaluation labels.
    q = load(base / "data/500K-04/rubrics.json")["temporal_reasoning"][1]
    assert "early November 2023" in q["answer"] and "February 25, 2024" in q["answer"]
    assert "135 days" in q["rubric"][0]
    assert q["source_chat_ids"] == {"first_event": [102], "second_event": [212]}
    end = date(2024, 2, 25)
    implied = end - timedelta(days=135)
    assert implied < date(2023, 11, 1)
    save(
        lab / "reference-check.csv",
        [
            {
                "assumed_start": start.isoformat(),
                "end": end.isoformat(),
                "days": (end - start).days,
                "basis": basis,
                "question_hash": digest(q),
            }
            for start, basis in [
                (implied, "backcalculated"),
                (date(2023, 11, 1), "earliest_November"),
                (date(2023, 11, 10), "illustration"),
            ]
        ],
    )


if __name__ == "__main__":
    diagnostic(Path(sys.argv[1]))
    audit(*map(Path, sys.argv[1:]))
    inspect_reference(Path(sys.argv[1]), Path(sys.argv[3]))
