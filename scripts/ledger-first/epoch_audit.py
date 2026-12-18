"""Score only after proposals, Cypher calculations and packets are frozen."""

import ast
import re
import sys
from collections import Counter
from pathlib import Path

import pyarrow.parquet as pq
from measure import files, group_sources, save, unpack
from reader import digest, load
from temporal_evaluate import CORRECTED, SCOPES, csv_rows, pickup


def direct(lab, base, overlay):
    decisions = {r["name"]: r for r in csv_rows(lab / "decisions.csv") if r["days"]}
    print("candidate counts", len(decisions))
    out = []
    src = base / "sources"
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            raw = batch.to_pylist()[0]
            scope = f"{split}-{int(raw['conversation_id']):02}"
            qs = ast.literal_eval(raw["probing_questions"])["temporal_reasoning"]
            for i, q in enumerate(qs):
                name = f"{scope}-{i + 1}"
                if name not in decisions:
                    continue
                r = decisions.pop(name)
                groups = group_sources(q, list(unpack(raw["chat"])))
                assert len(groups) == 2 and all(
                    any(g) and all(len(opts) <= 1 for opts in g) for g in groups
                )
                selected = [
                    ["u" + r[key]] in group
                    for key, group in zip(["start", "end"], groups, strict=True)
                ]
                other = load(overlay / scope / "rubrics.json")["temporal_reasoning"][i]
                scores = []
                for label in [q, other]:
                    matches = re.findall(r"\b(\d+) days?\b", " ".join(label["rubric"]))
                    assert len(matches) == 1
                    scores.append(int(matches[0] == r["days"]))
                out.append(
                    {
                        "name": name,
                        "days": r["days"],
                        "start_match": int(selected[0]),
                        "end_match": int(selected[1]),
                        "original": scores[0],
                        "corrected": scores[1],
                    }
                )
    assert not decisions
    print(
        "direct",
        {
            k: sum(v[k] for v in out)
            for k in ("start_match", "end_match", "original", "corrected")
        },
    )
    save(lab / "direct.csv", out)


def paired(lab, prior, base, overlay):
    arms = ["milestones", "epoch"]
    for f, n in [("coverage.csv", 200), ("grades.csv", 22)]:
        records = list(csv_rows(lab / f))
        assert Counter(r["arm"] for r in records) == {a: n for a in arms}
        assert {r["name"]: r for r in records if r["arm"] == arms[0]} == {
            r["name"]: r for r in csv_rows(prior / f) if r["arm"] == arms[0]
        }
    data = {(r["name"], r["arm"]): r for r in records}
    assert len(data) == 44
    answers = set()
    judgments = set()
    for name, arm, item in pickup(lab, arms):
        entry = data[name, arm]
        assert (
            len(item["evidence"]) <= 16000
            and digest(item["evidence"]) == entry["packet"]
        )
        answers.add(digest(item))
        answer = load(lab / "answers" / (digest(item) + ".json"))
        assert answer["finish"] == "stop" and entry["answer_hash"] == digest(
            answer["text"]
        )
        scope, j = name.rsplit("-", 1)
        keys = set()
        for label, folder in [("original", base / "data"), ("corrected", overlay)]:
            q = load(folder / scope / "rubrics.json")["temporal_reasoning"][int(j) - 1]
            assert q["question"] == item["question"]
            key = digest(
                {
                    "question": q["question"],
                    "reference": q["answer"],
                    "rubric": q["rubric"],
                    "response": answer["text"],
                }
            )
            keys.add(key)
            judgments.add(key)
            grade = load(lab / "grades" / (key + ".json"))
            assert grade["finish"] == "stop" and float(entry[label]) == grade["credit"]
        assert (len(keys) == 2) == (name in CORRECTED)
    for folder, keys in [("answers", answers), ("grades", judgments)]:
        print(
            folder,
            len(keys),
            "new",
            sum(not (prior / folder / (key + ".json")).exists() for key in keys),
        )
    changes = []
    for r in csv_rows(lab / "decisions.csv"):
        name = r["name"]
        if name.rsplit("-", 1)[0] not in SCOPES:
            continue
        a, b = [data[name, arm] for arm in arms]
        changes.append(
            {
                "name": name,
                "kind": "days"
                if r["days"]
                else ("unresolved" if int(r["route"]) else "other"),
                "original": float(b["original"]) - float(a["original"]),
                "corrected": float(b["corrected"]) - float(a["corrected"]),
            }
        )
    print(Counter((r["kind"], r["original"], r["corrected"]) for r in changes))
    save(lab / "changes.csv", changes)


if __name__ == "__main__":
    {"direct": direct, "paired": paired}[sys.argv[1]](*map(Path, sys.argv[2:]))
