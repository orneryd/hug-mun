"""Check synthesis-only allocation against unmodified user history on every task."""

import ast
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean

from clauses import csv_rows
from contained import decode
from dialogue_pack import stream
from dual_pack import flatten, sources
from identity_slots_dates import verify
from intact_score import paired
from measure import save
from measure_small import scorer
from reader import load
from repeated_content import Content, words
from span_read import bag


def run(s, notes, trace, dialogue, out):
    verify(notes, out, "preserve-seal.csv", "source-balance")
    targets = Content(s, s / "event-spans-v1", s / "selective-open-v1/trial")
    refs = {r["name"] for r in csv_rows(out / "scores.csv") if r["arm"] == "guided"}
    base = {}
    route = set()
    for scope, turns, labels, bank, docs, records in stream(
        s, notes, trace, dialogue, True
    ):
        tasks = [
            (cat, t) for cat, items in ast.literal_eval(labels).items() for t in items
        ]
        index = defaultdict(list)
        for j, t in enumerate(turns, 1):
            index[t["id"]].append(("u" if t["role"] == "user" else "a") + str(j))
        route.update(
            k
            for k, v in load(out / "preserve" / (scope + ".json")).items()
            if not v["guard"]
        )
        for (cat, t), (name, q, old, _, cap) in zip(tasks, records, strict=True):
            assert t["question"] == q
            status, users = sources(t.get("source_chat_ids"), index)
            aids = set()
            if status == "nonuser":
                ids = {index[z][0] for z in flatten(t["source_chat_ids"])}
                aids = {k for k in ids if k.startswith("a")}
                users = ids - aids
            available = words(bank, users)
            replies = set().union(
                *(bag(turns[int(k[1:]) - 1]["content"]) for k in aids)
            )
            _, query, rubric, alt, _ = targets.targets[name]
            evaluate = scorer(
                cap, users, aids, available, replies, query, rubric, alt, cat, t, turns
            )
            base[name] = evaluate(*decode(bank, old, docs, {}, {}, "history"))
        print(scope, flush=True)
    assert base.keys() == refs and len(refs) == 2000
    assert sum(r.get("ordered", 0) for r in base.values()) == 769
    rows = csv_rows(out / "scores.csv")
    methods = ("history", "guided", "expand", "user", "linked")
    result = []
    changes = []
    for method in methods:
        choices = {
            r["name"]: r for r in rows if r["arm"] == method and r["name"] in route
        }
        if method != "history":
            assert choices.keys() == route
        for version in ("original", "corrected"):
            totals = {"method": method, "version": version, "changed": len(choices)}
            for field, altname in (
                ("tokens", "tokens"),
                ("complete", "all"),
                ("ordered", "ordered"),
                ("seen", "shown"),
            ):
                totals[field] = sum(
                    int(choices[k][altname]) if k in choices else r.get(field, 0)
                    for k, r in base.items()
                )
            for field in ("content", "user", "reply"):
                score = version + field
                column = version + ("assistant" if field == "reply" else field)
                values = {
                    k: (
                        r[score],
                        float(choices[k][column]) if k in choices else r[score],
                    )
                    for k, r in base.items()
                    if score in r
                }
                totals[field] = mean(b for a, b in values.values())
                if method != "history":
                    changes.append(
                        {
                            "version": version,
                            "method": method,
                            "field": field,
                            **paired(values),
                        }
                    )
            result.append(totals)
    save(out / "history.csv", result)
    save(out / "history-changes.csv", changes)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
