"""Evaluate packets after graph construction. No labels enter model requests."""

import ast
import json
import sys
from pathlib import Path

import pyarrow.parquet as pq
from chain_audit import view
from chain_read import fit
from clauses import LIMIT, NOTES, csv_rows
from context_read import graph_inputs, select
from identity_audit import estimate
from measure import files, save, sha, unpack
from reader import load

MATCH = ("dual", "near", "rule", "linked", "history")
COMPARISONS = (
    ("context", "alone"),
    ("context_history", "alone_history"),
    ("alone", "linked"),
    ("context", "linked"),
    ("context", "dual"),
    ("alone", "dual"),
    ("context_history", "history"),
    ("alone_history", "history"),
    ("linked_history", "history"),
    ("context", "rule"),
    ("context", "near"),
)


def compare(paired, comparisons=COMPARISONS):
    stats = {}
    for new, control in comparisons:
        for name, subset in (
            ("all", paired),
            ("primary", [p for p in paired if p[new]["primary"]]),
        ):
            rows = [
                {
                    **p[new],
                    "control_hit": p[control]["hit"],
                    "control_visible": p[control]["visible"],
                }
                for p in subset
            ]
            stats[f"{new}_vs_{control}_{name}"] = {
                "count": len(rows),
                "changed": sum(
                    p[new]["evidence_sha"] != p[control]["evidence_sha"] for p in subset
                ),
                "ordering": estimate(rows, "hit"),
                "numbers": estimate(rows, "visible"),
            }
    return stats


def audit(
    work,
    root,
    dual,
    chain,
    alias,
    prior,
    frames,
    oc,
    beam,
    out,
    mode,
    *,
    load_graph=graph_inputs,
    select_arms=select,
    comparisons=COMPARISONS,
):
    caps = mode == "capped"
    originals = {
        (x["key"], int(x["index"]), x["arm"]): x
        for x in csv_rows(NOTES / "dual" / "coverage.csv")
        if x["arm"] in MATCH
    }
    archived = {
        r["name"]: r
        for r in csv_rows(NOTES / "dual" / "reader-coverage.csv")
        if r["arm"] in ("dual", "linked")
    }
    expected = {x["key"]: x for x in csv_rows(NOTES / "ledger-query" / "datasets.csv")}
    limits = (
        {(x["key"], x["index"], x["arm"]): x for x in load(work / "packets.json")}
        if caps
        else {}
    )
    src = beam / "sources"
    pairs = []
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            doc = batch.to_pylist()[0]
            n = int(doc["conversation_id"])
            if caps and n > 2:
                continue
            key = f"{split}-{n:02}"
            result = root / "runs" / key / "result.json"
            assert sha(result) == expected[key]["reads_sha"]
            data = load_graph(key, root, work, dual, chain, alias, prior, frames, oc)
            turns = list(unpack(doc["chat"]))
            labels = [
                (cat, q)
                for cat, bucket in ast.literal_eval(doc["probing_questions"]).items()
                for q in bucket
            ]
            for i, ((cat, q), hits, text) in enumerate(
                zip(
                    labels,
                    load(result),
                    load(root / "questions" / (key + ".json")),
                    strict=True,
                )
            ):
                assert q["question"] == text
                if (key, i, "dual") not in originals:
                    continue
                paths, arms = select_arms(data, hits["96"], text)
                row = {}
                for arm, groups in arms.items():
                    if caps:
                        r = limits.pop((key, i, arm))
                        pos = r["positions"]
                        assert (
                            pos == list(groups[0])[: len(pos)]
                            if len(pos) <= len(groups[0])
                            else pos
                            == groups[0] + groups[1][: len(pos) - len(groups[0])]
                        )
                    else:
                        _, pos, _, _ = fit(paths, groups, len, LIMIT)
                    assert len(pos) == len(set(pos))
                    obs = view(arm, paths, pos, cat, q, turns)
                    if caps and arm in ("dual", "linked"):
                        old = archived.pop(f"{key}-{i:02}-{arm}")
                        assert all(str(v) == old[k] for k, v in obs.items())
                    if not caps and arm in MATCH:
                        old = originals.pop((key, i, arm))
                        assert all(str(v) == old[k] for k, v in obs.items())
                    row[arm] = {
                        "key": key,
                        "index": i,
                        "task": cat,
                        "primary": int(n > 2),
                        **obs,
                    }
                    if caps:
                        row[arm].update(cap=r["cap"], tokens=r["tokens"])
                pairs.append(row)
            print(key, flush=True)
    assert not limits
    if caps:
        assert len(pairs) == 32 and not archived
    else:
        assert len(pairs) == 400 and not originals
    save(out / (mode + ".csv"), [r for p in pairs for r in p.values()])
    if caps:
        stats = {
            a: {
                "changed_vs_dual": sum(
                    p[a]["evidence_sha"] != p["dual"]["evidence_sha"] for p in pairs
                ),
                "changed_vs_alone": sum(
                    p[a]["evidence_sha"] != p["alone"]["evidence_sha"] for p in pairs
                ),
                "changed_vs_alone_history": sum(
                    p[a]["evidence_sha"] != p["alone_history"]["evidence_sha"]
                    for p in pairs
                ),
                "cited": sum(
                    p[a]["hit"]
                    for p in pairs
                    if p[a]["task"] == "event_ordering" and p[a]["status"] == "valid"
                ),
                "numbers": sum(
                    int(p[a]["visible"] or 0)
                    for p in pairs
                    if p[a]["task"] == "knowledge_update" and p[a]["status"] == "valid"
                ),
            }
            for a in pairs[0]
        }
    else:
        stats = compare(pairs, comparisons)
    (out / (mode + ".json")).write_text(json.dumps(stats, indent=2) + "\n")


if __name__ == "__main__":
    assert sys.argv[1] in ("capped", "coverage")
    audit(*map(Path, sys.argv[2:]), sys.argv[1])
