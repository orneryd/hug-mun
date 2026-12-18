"""Freeze all selected packets before opening the BEAM scoring files."""

import ast
import gzip
import json
import sys
from collections import defaultdict
from pathlib import Path

import pyarrow.parquet as pq
from chain_audit import view
from chain_read import render
from clauses import LIMIT, NOTES, csv_rows
from context_audit import compare
from intersection_audit import points
from measure import files, save, sha, unpack
from property_select import select
from reader import digest, load
from semantic_time import clauses

BUDGETS = ("matched", "ceiling")
ARMS = "AMGDPRFH"
PAIRS = [
    ("R", "D"),
    ("R", "P"),
    ("P", "D"),
    ("R", "F"),
    ("H", "G"),
    ("H", "R"),
    ("R", "M"),
    *[(k, "A") for k in "DPRFH"],
]


def choose(prev, root, lab, out):
    sealed = {
        r["scope"]: r["questions"]
        for r in csv_rows(NOTES / "implicit-time" / "inputs.csv")
    }
    sources = {r["key"]: r for r in csv_rows(NOTES / "ledger-query" / "datasets.csv")}
    inputs = defaultdict(dict)
    for scope, i, positions in load(prev / "coverage-private.json"):
        inputs[scope][i] = positions
    output = {}
    changes = []
    for r in csv_rows(out / "stores.csv"):
        scope = r["scope"]
        path = lab / "stores" / (scope + ".json.gz")
        assert sha(path) == r["index_sha"]
        with gzip.open(path, "rt") as stream:
            records = json.load(stream)
        qs = load(root / "questions" / (scope + ".json"))
        assert digest(qs) == sealed.pop(scope)
        hashes = sources.pop(scope)
        assert (
            sha(root / "parsed" / (scope + ".jsonl")) == hashes["hash"]
            and sha(root / "inputs" / (scope + ".json")) == hashes["input_sha"]
        )
        paths, index = clauses(scope, root)
        output[scope] = {}
        for i, positions in inputs.pop(scope).items():
            a = positions["A"]
            result = {}
            for budget in BUDGETS:
                cap = LIMIT if budget == "ceiling" else len(render(paths, a))
                picks = {"A": a}
                for arm in "MG":
                    picks[arm] = a + positions[arm] if budget == "ceiling" else a
                for arm in "DPRFH":
                    base = picks["G"] if arm == "H" else a
                    picks[arm], counts = select(
                        paths,
                        index,
                        records,
                        base,
                        qs[i],
                        cap,
                        arm if arm in "DP" else "R",
                        arm != "F",
                    )
                    changes.append(
                        {
                            "budget": budget,
                            "scope": scope,
                            "index": i,
                            "arm": arm,
                            **counts,
                        }
                    )
                result[budget] = picks
            output[scope][i] = result
        print(scope, flush=True)
    assert (
        not inputs
        and not sealed
        and not sources
        and sum(map(len, output.values())) == 400
    )
    (lab / "packets.json").write_text(json.dumps(output, separators=(",", ":")))
    save(out / "changes.csv", changes)


def score(
    root,
    beam,
    lab,
    out,
    *,
    baseline="shared-events",
    controls="AMG",
    arms=ARMS,
    comparisons=PAIRS,
):
    old = {
        (budget, r["key"], int(r["index"]), r["arm"]): r
        for budget in BUDGETS
        for r in csv_rows(NOTES / baseline / (budget + ".csv"))
        if r["arm"] in controls
    }
    raw = load(lab / "packets.json")
    pairs = {budget: [] for budget in BUDGETS}
    src = beam / "sources"
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            doc = batch.to_pylist()[0]
            scope = f"{split}-{int(doc['conversation_id']):02}"
            turns = list(unpack(doc["chat"]))
            labels = [
                (cat, q)
                for cat, bucket in ast.literal_eval(doc["probing_questions"]).items()
                for q in bucket
            ]
            assert [q["question"] for _, q in labels] == load(
                root / "questions" / (scope + ".json")
            )
            paths, _ = clauses(scope, root)
            for key, output in raw.pop(scope).items():
                i = int(key)
                cat, q = labels[i]
                for budget, picks in output.items():
                    prior = old[budget, scope, i, "A"]
                    common = {
                        "key": scope,
                        "index": i,
                        "task": cat,
                        "primary": int(prior["primary"]),
                    }
                    pair = {
                        k: common | view(k, paths, picks[k], cat, q, turns)
                        for k in arms
                    }
                    for arm in controls:
                        assert {k: str(v) for k, v in pair[arm].items()} == old.pop(
                            (budget, scope, i, arm)
                        )
                    for arm in (k for k in arms if k not in controls):
                        base = pair["G"] if arm in "HXZ" else pair["A"]
                        if arm in ("L", "W", "Z"):
                            assert pair[arm]["hit"] >= base["hit"]
                        else:
                            assert pair[arm]["hit"] == base["hit"]
                        assert pair[arm]["visible"] >= base["visible"]
                    pairs[budget].append(pair)
    assert not old and not raw
    summary = []
    stats = {}
    for budget, p in pairs.items():
        assert len(p) == 400
        save(out / (budget + ".csv"), [r for row in p for r in row.values()])
        stats[budget] = compare(p, comparisons)
        for arm in arms:
            for label in ("all", "primary"):
                rows = [r[arm] for r in p if label == "all" or r[arm]["primary"]]
                summary.append(
                    {
                        "budget": budget,
                        "arm": arm,
                        "subset": label,
                        "n": len(rows),
                        "chars": sum(r["chars"] for r in rows),
                        "ordering": sum(points(r, "ordering") for r in rows),
                        "updates": sum(points(r, "numbers") for r in rows),
                    }
                )
    save(out / "summary.csv", summary)
    (out / "intervals.json").write_text(json.dumps(stats, indent=2) + "\n")


if __name__ == "__main__":
    prev, root, beam, lab, out = map(Path, sys.argv[1:])
    choose(prev, root, lab, out)
    score(root, beam, lab, out)
