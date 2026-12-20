"""Keep links proposed from words separate from deductions about vehicle trajectories."""

import json
import sys
from pathlib import Path

import numpy as np
from clauses import csv_rows
from discover import graph, keywords, save, sha
from linkage import candidates, early, features, fields, reserve
from witness import before, conflicts, inputs, mask, vector


def run(s, notes, out):
    items, spec, roads, texts = inputs(notes, s / "repeated-events-v1/windows")
    for i, row in items.items():
        row["pattern"] = mask(row["pattern"], texts[i]["text"])
    bad = conflicts(items, roads, out / "native", out)
    states, narrowed = before(items, spec, roads, bad)
    turns = {r["id"]: r["received"] for r in items.values()}
    text = {r["id"]: texts[i]["text"] for i, r in items.items()}
    parsed = {}
    with (out / "parsed.jsonl").open() as lines:
        for line in lines:
            if line.startswith('["fiction",'):
                _, k, parts = json.loads(line)
                if k in text:
                    parsed[k] = fields(parts)
    assert set(parsed) == set(text)
    raw = {k: keywords(t) for k, t in text.items()}
    vecs = {k: np.asarray(vector(t)) for k, t in text.items()}
    words = {k: features(v) for k, v in parsed.items()}
    results = []
    cache = {}
    with graph(out) as execute:
        for stage in ("arrival", "final"):
            for i, r in items.items():
                k = r["id"]
                cut = r["received"] if stage == "arrival" else max(states)
                keys = [items[j]["id"] for j in states[cut]]
                docs = [
                    {
                        "ID": a,
                        "Turn": turns[a],
                        "Vector": vecs[a].tolist(),
                        "Text": text[a],
                    }
                    for a in keys
                ]
                assert sum(16 + len(text[a]) for a in keys) <= 16000
                changes = [(a, b) for a, b in narrowed if turns[a] <= cut]
                links, base, focus, alternate, _ = candidates(
                    keys,
                    turns,
                    vecs,
                    vecs[k],
                    parsed,
                    words,
                    words[k],
                    2 * len(keys),
                    cache,
                    raw,
                )
                retained, alternative, _ = reserve(keys, turns, cache)
                flat = execute(
                    {
                        "Query": text[k],
                        "Vector": vecs[k].tolist(),
                        "Reports": docs,
                        "Links": [],
                        "Adjacent": [],
                        "Cut": cut,
                    }
                )["Flat"]
                pre, preplain, _ = early(
                    keys, turns, cache, [], flat, words[k], words, vecs, vecs[k], False
                )
                fused, fplain, _ = early(
                    keys, turns, cache, [], flat, words[k], words, vecs, vecs[k], True
                )
                row = {
                    "stage": stage,
                    "report": k,
                    "possible": " ".join(sorted(states[cut][i])),
                    "contributors": " ".join(a for a, b in changes if b == k),
                }
                for name, first, second in (
                    ("main", links, base),
                    ("focus", focus, alternate),
                    ("reserved", retained, alternative),
                    ("early", pre, preplain),
                    ("rrf", fused, fplain),
                    ("solver", changes, []),
                ):
                    result = execute(
                        {
                            "Query": text[k],
                            "Vector": vecs[k].tolist(),
                            "Reports": docs,
                            "Links": first,
                            "Adjacent": second,
                            "Cut": cut,
                        }
                    )
                    for method, arm in (
                        ("Joint", name),
                        ("Recent", name + "_plain"),
                        ("Flat", "flat"),
                    ):
                        if method == "Recent" and name == "solver":
                            continue
                        top = " ".join((result[method] or [])[:2])
                        if arm in row:
                            assert row[arm] == top
                        row[arm] = top
                results.append(row)
    save(out / "witness.csv", results)


def score(notes, out, doc):
    assert sha(doc / "witness.csv") == sha(out / "witness.csv")
    key = {
        r["id"]: r["entity"]
        for r in csv_rows(notes / "temporal-agreement/routes-key.csv")
        if r["origin"] == r["id"]
    }
    old = {
        (r["stage"], r["report"]): r for r in csv_rows(notes / "find-prior/witness.csv")
    }
    rows = []
    for stage in ("arrival", "final"):
        cases = [r for r in csv_rows(out / "witness.csv") if r["stage"] == stage]
        assert len(cases) == len(key) == 18
        for r in cases:
            saved = old.pop((stage, r["report"]))
            assert (saved["possible"], saved["eligible"], saved["Joint"]) == (
                r["possible"],
                r["contributors"],
                r["solver"],
            )
        for arm in (
            "flat",
            "main_plain",
            "main",
            "focus_plain",
            "focus",
            "reserved_plain",
            "reserved",
            "early_plain",
            "early",
            "rrf_plain",
            "rrf",
            "solver",
        ):
            eligible = [r for r in cases if r["contributors"]]
            rows.append(
                {
                    "stage": stage,
                    "arm": arm,
                    "correct": sum(r["possible"] == key[r["report"]] for r in cases),
                    "wrong": sum(
                        len(r["possible"].split()) == 1
                        and r["possible"] != key[r["report"]]
                        for r in cases
                    ),
                    "ambiguous": sum(len(r["possible"].split()) > 1 for r in cases),
                    "abstain": sum(len(r["possible"].split()) != 1 for r in cases),
                    "conflicts": sum(not r["possible"] for r in cases),
                    "missing": sum(not r[arm] for r in cases),
                    "eligible": len(eligible),
                    "both": sum(
                        r["report"] in r[arm].split()
                        and bool(set(r["contributors"].split()) & set(r[arm].split()))
                        for r in eligible
                    ),
                }
            )
    assert not old
    save(out / "vehicles.csv", rows)


if __name__ == "__main__":
    {"run": run, "score": score}[sys.argv[1]](*map(Path, sys.argv[2:]))
