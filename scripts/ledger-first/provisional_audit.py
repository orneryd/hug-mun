"""Audit only after the graphs have been sealed. Match every prior union packet."""

import ast
import json
import sys
from pathlib import Path

import pyarrow.parquet as pq
from chain_audit import view
from chain_read import fit
from clauses import LIMIT, NOTES, csv_rows
from identity_audit import estimate
from measure import files, group_sources, save, sha, unpack
from provisional_read import inputs, packs
from reader import digest, load


def manifest(key, root, previous, alias, work, source, stores, control):
    folder = work / "stores" / key
    meta = load(folder / "sealed.json")
    audit = load(folder / "audit.json")
    assert key == meta["scope"] and meta["source"] == source[key]["hash"]
    assert sha(root / "runs" / key / "result.json") == source[key]["reads_sha"]
    assert sha(previous / "stores" / key / "paths.json") == stores[key]["paths_sha"]
    assert sha(alias / "stores" / key / "paths.json") == control[key]["paths_sha"]
    for name in ("groups", "revisions"):
        assert digest(load(folder / (name + ".json"))) == audit[name]
    for k, v in meta["counts"].items():
        if k != "NEXT_MENTION":
            assert int(stores[key][k]) == v
    return {
        "key": key,
        **{
            k: audit["counts"].get(k, 0)
            for k in (
                "mentions",
                "tracks",
                "risk",
                "attach",
                "split",
                "reassigned",
                "windows",
            )
        },
        "links": meta["counts"].get("NEXT_MENTION", 0),
        **{k + "_sha": audit[k] for k in ("groups", "revisions", "replies")},
        "graph_sha": meta["graph"],
        "paths_sha": sha(folder / "paths.json"),
    }


def opportunity(groups, direct, before, after, q, turns):
    """Post hoc source ceiling, independent of whether any quote supports an answer."""

    def covered(keys):
        ids = {"u" + k[1:].split(".")[0] for k in keys}
        return {
            i
            for i, choices in enumerate(labels)
            if any(opts and set(opts) <= ids for opts in choices)
        }

    labels = group_sources(q, turns)
    touched = {tuple(groups[k]) for k in direct if k in groups}
    connected = [k for k, v in groups.items() if tuple(v) in touched]
    old = covered(before)
    new = covered(after)
    reachable = covered(connected)
    tracked = covered(groups)
    assert reachable <= tracked
    return {
        "groups": len(labels),
        "control": len(old),
        "gained": len(new - old),
        "lost": len(old - new),
        "missed": len(labels) - len(old),
        "missed_tracked": len(tracked - old),
        "missed_seed_group": len(reachable - old),
    }


def run(root, base, previous, alias, work, out):
    def index(study, file="stores"):
        return {r["key"]: r for r in csv_rows(NOTES / study / (file + ".csv"))}

    source = index("ledger-query", "datasets")
    stores = index("ledger-chain")
    control = index("ledger-identity")
    old = {
        (r["key"], int(r["index"])): r
        for r in csv_rows(NOTES / "ledger-identity" / "coverage.csv")
    }
    rows = []
    manifests = []
    opportunities = []
    src = base / "sources"
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            doc = batch.to_pylist()[0]
            num = int(doc["conversation_id"])
            key = f"{split}-{num:02}"
            manifests.append(
                manifest(key, root, previous, alias, work, source, stores, control)
            )
            graphs = inputs(key, previous, alias, work)
            for graph in graphs[1:3]:
                for pos in graph.keys() & graphs[0].keys():
                    assert all(
                        graph[pos][k] == graphs[0][pos][k]
                        for k in ("ID", "Turn", "Offset", "Quote", "Next", "Previous")
                    )
            texts = load(root / "questions" / (key + ".json"))
            turns = list(unpack(doc["chat"]))
            labels = [
                (cat, q)
                for cat, group in ast.literal_eval(doc["probing_questions"]).items()
                for q in group
            ]
            for i, ((cat, q), text, result) in enumerate(
                zip(
                    labels,
                    texts,
                    load(root / "runs" / key / "result.json"),
                    strict=True,
                )
            ):
                assert q["question"] == text
                if cat not in ("event_ordering", "knowledge_update"):
                    continue
                paths, arms = packs(*graphs, result["96"], text)
                _, before, _, _ = fit(paths, arms["alias"], len, LIMIT)
                check = view("union", paths, before, cat, q, turns)
                oldrow = old.pop((key, i))
                assert all(str(v) == oldrow[k] for k, v in check.items())
                for arm in ("split", "open"):
                    _, after, _, _ = fit(paths, arms[arm], len, LIMIT)
                    new = view(arm, paths, after, cat, q, turns)
                    assert all(
                        new[k] == check[k] for k in ("status", "groups", "required")
                    )
                    if (
                        cat == "event_ordering"
                        and new["status"] == "valid"
                        and arm == "split"
                    ):
                        detail = opportunity(
                            graphs[3], arms[arm][0], before, after, q, turns
                        )
                        assert (
                            detail["control"] == check["hit"]
                            and detail["groups"] == check["groups"]
                        )
                        opportunities.append({"key": key, "index": i, **detail})
                    rows.append(
                        dict(
                            key=key,
                            index=i,
                            task=cat,
                            primary=int(num > 2),
                            added=len(set(after) - set(before)),
                            dropped=len(set(before) - set(after)),
                            control_hit=check["hit"],
                            control_visible=check["visible"],
                            control_sha=check["evidence_sha"],
                            **new,
                        )
                    )
    assert not old and len(rows) == 800 and len(manifests) == 100
    save(out / "opportunity.csv", opportunities)
    save(out / "coverage.csv", rows)
    save(out / "stores.csv", manifests)
    summary = {}
    for arm in ("split", "open"):
        for name in ("all", "primary"):
            sample = [
                r for r in rows if r["arm"] == arm and (name == "all" or r["primary"])
            ]
            summary[arm + "_" + name] = {
                "questions": len(sample),
                "changed": sum(r["control_sha"] != r["evidence_sha"] for r in sample),
                "ordering": estimate(sample, "hit"),
                "numbers": estimate(sample, "visible"),
            }
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
