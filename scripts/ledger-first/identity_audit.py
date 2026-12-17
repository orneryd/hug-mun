"""Paired retrieval audit. Labels never enter the importer or the selection policy."""

import ast
import json
import sys
from pathlib import Path

import pyarrow.parquet as pq
from chain_audit import view
from chain_cross import cross_groups
from chain_read import candidates, fit, ranker
from clauses import LIMIT, NOTES, csv_rows
from measure import files, save, sha, unpack
from reader import load
from summary_ledger import interval


def union(literal, alias, hits, question):
    direct, left = cross_groups(literal, candidates(literal, hits, question))
    other, right = cross_groups(alias, candidates(alias, hits, question))
    assert direct == other
    paths = alias | literal
    order = sorted(set(left) | set(right), key=ranker(paths, question))
    _, control, _, _ = fit(paths, (direct, left), len, LIMIT)
    _, merged, _, _ = fit(paths, (direct, order), len, LIMIT)
    return paths, control, merged, len(set(right) - set(left))


def estimate(rows, metric):
    sample = [
        r
        for r in rows
        if r["status"] == "valid"
        and r["task"]
        == ("knowledge_update" if metric == "visible" else "event_ordering")
        and r[metric] != ""
    ]
    before = sum(int(r["control_" + metric]) for r in sample)
    after = sum(int(r[metric]) for r in sample)
    stats = [
        (r["key"], int(r[metric]) - int(r["control_" + metric]), int(r["groups"]))
        for r in sample
    ]
    return {
        "n": len(sample),
        "denominator": sum(n for _, _, n in stats),
        "before": before,
        "after": after,
        "wins": sum(y > 0 for _, y, _ in stats),
        "losses": sum(y < 0 for _, y, _ in stats),
        "interval_pp": interval(stats),
    }


def run(root, base, previous, work, out):
    source = {r["key"]: r for r in csv_rows(NOTES / "ledger-query" / "datasets.csv")}
    prior = NOTES / "ledger-chain"
    stores = {r["key"]: r for r in csv_rows(prior / "stores.csv")}
    control = {
        (r["key"], int(r["index"])): r
        for r in csv_rows(prior / "coverage.csv")
        if r["arm"] == "cross"
    }
    rows = []
    manifests = []
    src = base / "sources"
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            doc = batch.to_pylist()[0]
            key = f"{split}-{int(doc['conversation_id']):02}"
            old = previous / "stores" / key / "paths.json"
            folder = work / "stores" / key
            results = root / "runs" / key / "result.json"
            meta = load(folder / "sealed.json")
            policy = load(folder / "policy.json")
            assert key == policy["scope"] == meta["scope"]
            assert (
                sha(old) == stores[key]["paths_sha"]
                and sha(results) == source[key]["reads_sha"]
                and meta["source"] == source[key]["hash"]
            )
            counts = policy["outcomes"]
            assert meta["counts"].get("NEXT_MENTION", 0) == counts.get("candidate", 0)
            assert set(counts) <= {"candidate", "review", "reject"}
            for field in (
                "Message",
                "Observation",
                "Clause",
                "PART_OF",
                "SUPPORTED_BY",
                "NEXT_REPORT",
                "NEXT",
            ):
                assert int(stores[key][field]) == meta["counts"][field]
            literal, alias = load(old), load(folder / "paths.json")
            for pos in literal.keys() & alias.keys():
                assert all(
                    literal[pos][k] == alias[pos][k]
                    for k in ("ID", "Turn", "Offset", "Quote", "Next", "Previous")
                )
            manifests.append(
                {
                    "key": key,
                    "proposed": policy["count"],
                    "candidate": counts.get("candidate", 0),
                    "review": counts.get("review", 0),
                    "reject": counts.get("reject", 0),
                    "policy_sha": policy["sha"],
                    "graph_sha": meta["graph"],
                    "paths_sha": sha(folder / "paths.json"),
                }
            )
            texts = load(root / "questions" / (key + ".json"))
            turns = list(unpack(doc["chat"]))
            labels = [
                (c, q)
                for c, group in ast.literal_eval(doc["probing_questions"]).items()
                for q in group
            ]
            for i, ((cat, q), text, result) in enumerate(
                zip(labels, texts, load(results), strict=True)
            ):
                assert q["question"] == text
                if cat not in ("event_ordering", "knowledge_update"):
                    continue
                paths, before, after, extra = union(literal, alias, result["96"], text)
                oldrow = control.pop((key, i))
                check = view("cross", paths, before, cat, q, turns)
                assert all(str(v) == oldrow[k] for k, v in check.items())
                new = view("union", paths, after, cat, q, turns)
                assert all(new[k] == check[k] for k in ("status", "groups", "required"))
                rows.append(
                    {
                        "key": key,
                        "index": i,
                        "task": cat,
                        "primary": int(int(doc["conversation_id"]) > 2),
                        "extra_candidates": extra,
                        "added": len(set(after) - set(before)),
                        "dropped": len(set(before) - set(after)),
                        "control_hit": check["hit"],
                        "control_visible": check["visible"],
                        "control_sha": check["evidence_sha"],
                        **new,
                    }
                )
    assert not control and len(rows) == 400 and len(manifests) == 100
    save(out / "coverage.csv", rows)
    save(out / "stores.csv", manifests)
    summary = {}
    for name, sample in [("primary", [r for r in rows if r["primary"]]), ("all", rows)]:
        summary[name] = {
            "questions": len(sample),
            "changed": sum(r["control_sha"] != r["evidence_sha"] for r in sample),
            "ordering": estimate(sample, "hit"),
            "numbers": estimate(sample, "visible"),
        }
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
