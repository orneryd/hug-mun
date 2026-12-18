"""Score only after the native importer and all choices are frozen."""

import re
import sys
from pathlib import Path

from clauses import csv_rows
from history_trial import ARMS
from leads_luna import body, identity
from measure import save
from reader import digest, load, original
from request_audit import compare
from resolve_audit import labels
from temporal_evaluate import CORRECTED


def audit(lab, prev, last, base, overlay, notes):
    previous = notes.parent / "temporal-referents"
    old = {
        r["name"]: r
        for r in csv_rows(previous / "decisions.csv")
        if r["arm"] == "revisions"
    }
    credit = {
        r["name"]: r
        for r in csv_rows(previous / "credit.csv")
        if r["arm"] == "revisions"
    }
    questions = load(prev / "split/packets.json")
    gold = {name: g for name, _, _, g in labels(base)}
    assert len(gold) == 200 and sum(bool(g) for g in gold.values()) == 195
    rows = list(csv_rows(lab / "decisions.csv"))
    assert len(rows) == len({(r["name"], r["arm"]) for r in rows}) == 800
    for r in rows:
        n = r["name"]
        scope, j = n.rsplit("-", 1)
        if r["arm"] == "prior":
            assert all(r[k] == old[n][k] for k in r if k != "arm")
        item = {k: questions[n][k] for k in ("question", "evidence")}
        assert (
            len(item["evidence"]) == int(r["chars"]) <= 16000
            and digest(item["evidence"]) == r["packet"]
        )
        if r["direct"] == "1":
            text = f"{r['days']} days."
            grader = last
        else:
            saved = load(prev / "answers" / (digest(item) + ".json"))
            assert saved["finish"] == "stop" and saved["id"] == identity(
                body(original(), item, 1100)
            )
            text = saved["text"]
            grader = prev
        assert digest(text) == credit[n]["answer_hash"]
        r["answer_hash"] = digest(text)
        g = gold[n]
        for i, k in enumerate("ab"):
            t = r["turn_" + k]
            r["hit_" + k] = int(bool(t) and int(t) in g[i]) if g else ""
        r["source_hits"] = r["hit_a"] + r["hit_b"] if g else ""
        for field, folder in [("original", base / "data"), ("corrected", overlay)]:
            q = load(folder / scope / "rubrics.json")["temporal_reasoning"][int(j) - 1]
            assert q["question"] == item["question"]
            task = {
                "question": q["question"],
                "response": text,
                "reference": q["answer"],
                "rubric": q["rubric"],
            }
            key = digest(task)
            assert key == credit[n][field + "_grade"]
            result = load(grader / "grades" / (key + ".json"))
            assert result["finish"] == "stop" and result["credit"] == float(
                credit[n][field]
            )
            r[field] = result["credit"]
            numbers = re.findall(
                r"\b([0-9]+)\s+days?\b", " ".join(q["rubric"]), re.IGNORECASE
            )
            r[field + "_pair"] = int(
                r["source_hits"] == 2 and bool(r["days"]) and numbers == [r["days"]]
            )
        assert (credit[n]["original_grade"] != credit[n]["corrected_grade"]) == (
            n in CORRECTED
        )
    compare(
        rows,
        ["original", "corrected", "original_pair", "corrected_pair"],
        notes,
        "scores.csv",
        ARMS,
        [
            ("prior", "abstract"),
            ("abstract", "history"),
            ("history", "nearby"),
            ("prior", "history"),
        ],
    )
    for arm in ARMS:
        sub = [x for x in rows if x["arm"] == arm]
        print(
            arm,
            {
                k: sum(r[k] or 0 for r in sub)
                for k in [
                    "original",
                    "corrected",
                    "original_pair",
                    "corrected_pair",
                    "source_hits",
                ]
            },
        )
    save(notes / "credit.csv", rows)
    for src in ("inventory.csv", "build/history-gate.txt"):
        (notes / Path(src).name).write_bytes((lab / src).read_bytes())


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
