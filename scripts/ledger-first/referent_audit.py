"""After freeze only. Grade exact graph answers and verify unchanged reader credits."""

import re
import sys
from contextlib import closing
from pathlib import Path

from clauses import csv_rows
from leads_luna import body, identity
from measure import save, sha
from reader import GRADE, call, digest, load, original
from referent_trial import ARMS
from request_audit import compare
from resolve_audit import labels
from temporal_classify import client
from temporal_evaluate import CORRECTED


def audit(lab, prev, base, overlay, notes):
    stamps = {
        r["path"]: r["sha256"]
        for r in csv_rows(notes.parent / "temporal-independent/hashes.csv")
    }
    assert sha(prev / "temporal.csv") == stamps["temporal.csv"]
    saved = {
        r["name"]: r for r in csv_rows(prev / "temporal.csv") if r["arm"] == "split"
    }
    former = {
        r["name"]: r
        for r in csv_rows(notes.parent / "temporal-assertions/rivals.csv")
        if r["arm"] == "referent"
    }
    gold = {name: g for name, _, _, g in labels(base)}
    source = load(prev / "split/packets.json")
    decisions = {(r["name"], r["arm"]): r for r in csv_rows(lab / "decisions.csv")}
    assert (
        len(saved) == 200
        and len(decisions) == 600
        and sum(bool(g) for g in gold.values()) == 195
    )
    grades = lab / "grades"
    grades.mkdir(exist_ok=True)
    rows = []
    changed = set()
    with closing(client("judge")) as c:
        for name, packet in source.items():
            scope, j = name.rsplit("-", 1)
            item = {k: packet[k] for k in ("question", "evidence")}
            key = digest(item)
            response = load(prev / "answers" / (key + ".json"))
            assert response["id"] == identity(body(original(), item, 1100))
            assert (
                response["finish"] == "stop"
                and digest(response["text"]) == saved[name]["answer_hash"]
            )
            g = gold[name]
            for arm in ARMS:
                d = decisions.get((name, arm), {})
                if arm == "sentence" and name in former:
                    assert all(d[k] == former[name][k] for k in ("a", "b", "days"))
                if d:
                    assert (
                        d["packet"] == digest(item["evidence"]) == saved[name]["packet"]
                    )
                    assert int(d["chars"]) == len(item["evidence"]) <= 16000
                direct = d.get("direct") == "1"
                answer = f"{d['days']} days." if direct else response["text"]
                r = {
                    "name": name,
                    "arm": arm,
                    "direct": int(direct),
                    "answer_hash": digest(answer),
                }
                for i, k in enumerate("ab"):
                    t = d.get("turn_" + k)
                    r["cited_" + k] = int(bool(t and int(t) in g[i])) if g else ""
                r["both"] = int(bool(r["cited_a"] and r["cited_b"])) if g else ""
                for label, path in [
                    ("original", base / "data"),
                    ("corrected", overlay),
                ]:
                    q = load(path / scope / "rubrics.json")["temporal_reasoning"][
                        int(j) - 1
                    ]
                    assert q["question"] == item["question"]
                    task = {
                        "question": q["question"],
                        "reference": q["answer"],
                        "rubric": q["rubric"],
                        "response": answer,
                    }
                    if direct:
                        out = grades / (digest(task) + ".json")
                        if out not in changed:
                            call(c, "judge", out, GRADE, task)
                        changed.add(out)
                    else:
                        out = prev / "grades" / (digest(task) + ".json")
                    result = load(out)
                    assert result["finish"] == "stop" and result["credit"] in (
                        0,
                        0.5,
                        1,
                    )
                    r[label] = result["credit"]
                    if not direct:
                        assert r[label] == float(saved[name][label])
                    numbers = re.findall(
                        r"\b([0-9]+)\s+days?\b", " ".join(q["rubric"]), re.IGNORECASE
                    )
                    r[label + "_pair"] = int(
                        bool(r["both"] and d.get("days") and numbers == [d["days"]])
                    )
                    r[label + "_grade"] = digest(task)
                assert (r["original_grade"] != r["corrected_grade"]) == (
                    name in CORRECTED
                )
                rows.append(r)
    save(notes / "credit.csv", rows)
    compare(
        rows,
        ["original", "corrected", "original_pair", "corrected_pair"],
        notes,
        "reader.csv",
        ARMS,
        [
            ("split", "sentence"),
            ("sentence", "context"),
            ("context", "revisions"),
            ("split", "revisions"),
        ],
    )
    for mode in ARMS:
        group = [x for x in rows if x["arm"] == mode]
        print(
            mode,
            {
                k: sum(x[k] or 0 for x in group)
                for k in (
                    "direct",
                    "original",
                    "corrected",
                    "cited_a",
                    "cited_b",
                    "original_pair",
                    "corrected_pair",
                )
            },
        )
    print(len(changed), "distinct graph answer judge inputs")
    for path in [
        "inventory.csv",
        "bindings.csv",
        "decisions.csv",
        "build/referents-axioms.txt",
    ]:
        (notes / Path(path).name).write_bytes((lab / path).read_bytes())


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
