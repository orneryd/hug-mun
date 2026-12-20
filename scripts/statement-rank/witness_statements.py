"""Evaluate statement views without access to the vehicle key at retrieval."""

import json
import sys
from pathlib import Path

import numpy as np
from clauses import csv_rows
from discover import graph, keywords, save, sha
from linkage import candidates, early, features
from statement import VIEWS, mentions, select
from witness import before, conflicts, inputs, mask, vector


def run(s, notes, previous, out):
    items, spec, roads, texts = inputs(notes, s / "repeated-events-v1/windows")
    for i, r in items.items():
        r["pattern"] = mask(r["pattern"], texts[i]["text"])
    bad = conflicts(items, roads, out / "native", out)
    states, changes = before(items, spec, roads, bad)
    turn = {r["id"]: r["received"] for r in items.values()}
    text = {r["id"]: texts[i]["text"] for i, r in items.items()}
    local = {}
    with (previous / "parsed.jsonl").open() as f:
        for line in f:
            if line.startswith('["fiction",'):
                _, k, data = json.loads(line)
                if k in text:
                    local[k] = mentions(text[k], data)
    assert set(local) == set(text)
    raw = {k: keywords(v) for k, v in text.items()}
    parts = {k: [m.clause for m in ms] for k, ms in local.items()}
    terms = {k: features(p) for k, p in parts.items()}
    vecs = {k: vector(v) for k, v in text.items()}
    values = {k: np.asarray(v) for k, v in vecs.items()}
    cache = {}
    results = []
    with graph(out) as db:
        for stage in ("arrival", "final"):
            for idx, row in items.items():
                k = row["id"]
                cut = row["received"] if stage == "arrival" else max(states)
                ids = [items[i]["id"] for i in states[cut]]
                assert sum(len(text[a]) + 16 for a in ids) <= 16000
                docs = [
                    {"ID": a, "Text": text[a], "Turn": turn[a], "Vector": vecs[a]}
                    for a in ids
                ]
                active = [(a, b) for a, b in changes if turn[a] <= cut]
                baseline = db(
                    {
                        "Query": text[k],
                        "Vector": vecs[k],
                        "Reports": docs,
                        "Cut": cut,
                        "Links": active,
                        "Adjacent": [],
                    }
                )
                candidates(
                    ids,
                    turn,
                    values,
                    values[k],
                    parts,
                    terms,
                    terms[k],
                    2 * len(ids),
                    cache,
                    raw,
                )
                links, _, offsets = early(
                    ids,
                    turn,
                    cache,
                    [],
                    baseline["Flat"],
                    terms[k],
                    terms,
                    values,
                    values[k],
                    True,
                )
                hits, _, _ = select(
                    db,
                    text[k],
                    vecs[k],
                    cut,
                    text,
                    turn,
                    vecs,
                    links,
                    offsets,
                    local,
                    terms[k] | raw[k],
                )
                results.append(
                    {
                        "stage": stage,
                        "subject_report": k,
                        "possible": " ".join(sorted(states[cut][idx])),
                        "contributors": " ".join(a for a, b in active if b == k),
                        "candidate": int(
                            any(b == k and (a, b) in active for a, b in links)
                        ),
                        "solver": " ".join((baseline["Joint"] or [])[:2]),
                        **{VIEWS[m]: " ".join(p) for m, p in hits.items()},
                    }
                )
    save(out / "witness.csv", results)


def score(notes, out, pub):
    assert sha(pub / "witness.csv") == sha(out / "witness.csv")
    truth = {
        r["id"]: r["entity"]
        for r in csv_rows(notes / "temporal-agreement/routes-key.csv")
        if r["origin"] == r["id"]
    }
    old = {
        (r["stage"], r["report"]): r
        for r in csv_rows(notes / "claim-paths/witness.csv")
    }
    totals = []
    for stage in ("arrival", "final"):
        cases = [r for r in csv_rows(out / "witness.csv") if r["stage"] == stage]
        assert len(cases) == len(truth) == 18
        for r in cases:
            saved = old.pop((stage, r["subject_report"]))
            assert all(r[k] == saved[k] for k in ("possible", "contributors", "solver"))
        for method in (*VIEWS.values(), "solver"):
            totals.append(
                {
                    "stage": stage,
                    "method": method,
                    "correct": sum(
                        r["possible"] == truth[r["subject_report"]] for r in cases
                    ),
                    "wrong": sum(
                        len(r["possible"].split()) == 1
                        and r["possible"] != truth[r["subject_report"]]
                        for r in cases
                    ),
                    "ambiguous": sum(len(r["possible"].split()) > 1 for r in cases),
                    "conflicts": sum(not r["possible"] for r in cases),
                    "withheld": sum(len(r["possible"].split()) != 1 for r in cases),
                    "no_path": sum(not r[method] for r in cases),
                    "eligible": sum(bool(r["contributors"]) for r in cases),
                    "available": sum(
                        int(r["candidate"])
                        if method != "solver"
                        else int(bool(r["contributors"]))
                        for r in cases
                    ),
                    "both": sum(
                        r["subject_report"] in r[method].split()
                        and bool(
                            set(r[method].split()) & set(r["contributors"].split())
                        )
                        for r in cases
                    ),
                }
            )
    assert not old
    save(out / "vehicles.csv", totals)


if __name__ == "__main__":
    {"run": run, "score": score}[sys.argv[1]](*map(Path, sys.argv[2:]))
