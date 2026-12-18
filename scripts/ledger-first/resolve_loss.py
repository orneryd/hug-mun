"""Offline trace of changes in coverage. Never pass assessment labels to a model."""

import ast
import json
import sys
from pathlib import Path

import pyarrow.parquet as pq

from chain_read import fit
from clauses import LIMIT, csv_rows
from measure import files, group_sources, save, unpack
from reader import digest, load
from resolve_read import inputs, retrieve


def trace(work, root, dual, chain, alias, prior, frames, oc, beam, out):
    rows = csv_rows(work / "coverage.csv")
    ordered = {
        (r["key"], r["index"])
        for r in rows
        if r["arm"] == "Hybrid_mentions" and r["task"] == "event_ordering"
    }
    routes = csv_rows(out / "routing.csv")
    keys = {(r["scope"], r["index"]) for r in routes}
    assert ordered <= keys and len(keys) == len(routes)
    flagged = {(r["scope"], r["index"]) for r in routes if r["route"] == "report_order"}
    save(
        out / "route-check.csv",
        [
            {
                "questions": len(keys),
                "ordering": len(ordered),
                "routed": len(flagged),
                "matched": len(ordered & flagged),
                "extra": len(flagged - ordered),
                "missed": len(ordered - flagged),
            }
        ],
    )
    controls = {
        (r["key"], r["index"]): int(r["hit"])
        for r in rows
        if r["arm"] == "Hybrid_mentions"
        and r["task"] == "event_ordering"
        and r["status"] == "valid"
    }
    delta = {
        (r["key"], int(r["index"])): int(r["hit"]) - v
        for r in rows
        if r["arm"] == "same_mentions"
        and (v := controls.get((r["key"], r["index"]))) is not None
        and int(r["hit"]) != v
    }
    source = beam / "sources"
    changes = []
    samples = []
    for split, path in files(source / "100K/data.parquet", source, source / "10M"):
        if not any(k.startswith(split + "-") for k, i in delta):
            continue
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            doc = batch.to_pylist()[0]
            key = f"{split}-{int(doc['conversation_id']):02}"
            selected = [i for k, i in delta if k == key]
            if not selected:
                continue
            graph = inputs(key, root, work, dual, chain, alias, prior, frames, oc)
            turns = list(unpack(doc["chat"]))
            labels = [
                q
                for bucket in ast.literal_eval(doc["probing_questions"]).values()
                for q in bucket
            ]
            rankings = load(root / "runs" / key / "result.json")
            old = load(work / "previous" / "verified" / (key + ".json"))
            new = load(work / "verified" / (key + ".json"))["same"]
            for i in selected:
                q = labels[i]
                paths, arms = retrieve(graph, rankings[i]["96"], q["question"])

                def packet(arm, paths=paths, arms=arms):
                    ids = fit(paths, arms[arm], len, LIMIT)[1]
                    return {f"u{paths[k]['Turn']}" for k in ids}

                a, b = packet("Hybrid_mentions"), packet("same_mentions")
                net = 0
                for j, g in enumerate(group_sources(q, turns)):
                    refs = {x for items in g for x in items}
                    if bool(a & refs) == bool(b & refs):
                        continue
                    direction = int(bool(b & refs)) - int(bool(a & refs))
                    net += direction
                    lost = []
                    for topic in old[i]["Hybrid"]:
                        seq = old[i]["paths"][topic]["report"]
                        keep = new[i]["paths"][topic]["report"]
                        for pos in seq:
                            if (
                                pos not in keep
                                and "u" + pos[1:].split(".")[0] in a & refs
                            ):
                                lost.append((pos, seq[0]))
                                samples.append(
                                    [
                                        key,
                                        i,
                                        j,
                                        paths[pos]["Quote"],
                                        paths[seq[0]]["Quote"],
                                    ]
                                )
                    changes.append(
                        {
                            "scope": key,
                            "index": i,
                            "group": j,
                            "direction": direction,
                            "dropped_paths": len(lost),
                            "hash": digest(lost),
                        }
                    )
                assert net == delta.pop((key, i))
    assert not delta
    save(out / "loss.csv", changes)
    (work / "lost.json").write_text(json.dumps(samples))


if __name__ == "__main__":
    trace(*map(Path, sys.argv[1:]))
