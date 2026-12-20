"""Find the arrival that narrows an older report, before opening the answer key."""

import hashlib
import sys
from pathlib import Path

import numpy as np
from action_windows_revision import mask
from action_windows_tracks import conflicts, domains, inputs
from clauses import csv_rows
from discover import graph, keywords, recent, save, sha
from intact_police import options


def vector(text):
    values = np.zeros(256, dtype=np.float32)
    for word in sorted(keywords(text)):
        values[hashlib.sha256(word.encode()).digest()[0]] += 1
    assert values.any()
    return (values / np.linalg.norm(values)).tolist()


def before(items, spec, roads, bad):
    first = min(r["received"] for r in items.values())
    known = [x for x in spec["anchors"] if x[-1] <= first]
    seen = {}
    links = []
    snapshots = {}
    for i, row in sorted(items.items(), key=lambda kv: kv[1]["received"]):
        t = row["received"]
        pool = domains(items, known, roads, t)
        assert set(pool) == set(seen) | {i}
        current = {}
        for j in pool:
            possible = options(pool, bad, j, set(pool) - {j})
            assert possible
            if j != i:
                assert possible <= seen[j]
                if possible < seen[j]:
                    links.append([row["id"], items[j]["id"]])
            current[j] = possible
        seen = current
        snapshots[t] = current
    snapshots[max(x[-1] for x in spec["anchors"])] = seen
    return snapshots, links


def run(s, notes, out):
    items, spec, roads, texts = inputs(notes, s / "repeated-events-v1/windows")
    for i, x in items.items():
        x["pattern"] = mask(x["pattern"], texts[i]["text"])
    bad = conflicts(items, roads, out / "native", out)
    states, links = before(items, spec, roads, bad)
    turns = {x["id"]: x["received"] for x in items.values()}
    rows = []
    with graph(out) as execute:
        for stage in ("arrival", "final"):
            for i, row in items.items():
                name = row["id"]
                cut = row["received"] if stage == "arrival" else max(states)
                candidates = states[cut][i]
                docs = [
                    {
                        "ID": items[j]["id"],
                        "Text": texts[j]["text"],
                        "Turn": items[j]["received"],
                        "Vector": vector(texts[j]["text"]),
                    }
                    for j in states[cut]
                ]
                active = [p for p in links if turns[p[0]] <= cut]
                eligible = [a for a, b in active if b == name]
                ids = [r["ID"] for r in docs]
                assert sum(len(d["Text"]) + 16 for d in docs) <= 16000
                result = execute(
                    {
                        "Reports": docs,
                        "Links": active,
                        "Adjacent": recent(ids, ids, turns.get),
                        "Query": texts[i]["text"],
                        "Vector": vector(texts[i]["text"]),
                        "Cut": cut,
                    }
                )
                entry = {
                    "report": name,
                    "stage": stage,
                    "possible": " ".join(sorted(candidates)),
                    "eligible": " ".join(eligible),
                }
                for m in ("Joint", "Flat", "Recent", "Destination"):
                    top = result[m][:2]
                    entry[m] = " ".join(top)
                    entry[m + "_pair"] = int(
                        name in top and bool(set(top) & set(eligible))
                    )
                rows.append(entry)
    save(out / "witness.csv", rows)
    save(out / "relations.csv", [{"newer": a, "earlier": b} for a, b in links])


def score(notes, out, locks):
    assert sha(locks / "witness.csv") == sha(out / "witness.csv")
    gold = {
        r["id"]: r["entity"]
        for r in csv_rows(notes / "temporal-agreement/routes-key.csv")
        if r["origin"] == r["id"]
    }
    baseline = {
        (r["stage"], r["report"]): r["possible"]
        for r in csv_rows(notes / "temporal-answer-spans/police/choices.csv")
        if r["updates"] == "none"
    }
    results = []
    for stage in ("arrival", "final"):
        rows = [r for r in csv_rows(out / "witness.csv") if r["stage"] == stage]
        assert len(rows) == len(gold) == 18
        for r in rows:
            assert r["possible"] == baseline.pop((stage, r["report"]))
        results.append(
            {
                "stage": stage,
                "correct": sum(r["possible"] == gold[r["report"]] for r in rows),
                "wrong": sum(
                    len(r["possible"].split()) == 1
                    and r["possible"] != gold[r["report"]]
                    for r in rows
                ),
                "ambiguous": sum(len(r["possible"].split()) > 1 for r in rows),
                "withheld": sum(len(r["possible"].split()) != 1 for r in rows),
                "conflicts": sum(not r["possible"] for r in rows),
                "eligible": sum(bool(r["eligible"]) for r in rows),
                "no_path": sum(not r["Joint"] for r in rows),
                **{
                    m: sum(int(r[m + "_pair"]) for r in rows)
                    for m in ("Joint", "Flat", "Recent", "Destination")
                },
            }
        )
    assert not baseline
    save(out / "vehicles.csv", results)


if __name__ == "__main__":
    {"run": run, "score": score}[sys.argv[1]](*map(Path, sys.argv[2:]))
