"""Post hoc stability only. Do not construct answer packets or load reference answers."""

import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from clauses import csv_rows
from dual_graph import gate
from intersection_hints import excerpts, hint
from intersection_loop import (
    Corpus,
    adjacency,
    loops,
    reconcile,
    report_trail,
    summarize,
)
from intersection_replay import relations
from measure import documents, files, save, unpack
from reader import load
from semantic_time import bonuses, clauses, mentioned, window


def diagnostic(folder, root, beam, m3, roles, entity, out):
    from embed_m3 import check, fingerprint, texts

    pending = defaultdict(list)
    for r in csv_rows(out / "queries.csv"):
        if r["stop"] == "limit":
            pending[r["key"]].append(int(r["index"]))
    original = defaultdict(list)
    for r in csv_rows(out / "rounds.csv"):
        original[r["key"], int(r["index"])].append(r["state"])
    edges = relations()
    results = []
    src = beam / "sources"
    with ThreadPoolExecutor(2) as pool, gate("intersection") as apply:
        for split, path in files(src / "100K/data.parquet", src, src / "10M"):
            for batch in pq.ParquetFile(path).iter_batches(
                batch_size=1, columns=["conversation_id", "chat"]
            ):
                doc = batch.to_pylist()[0]
                scope = f"{split}-{int(doc['conversation_id']):02}"
                if scope not in pending:
                    continue
                docs = documents(list(unpack(doc["chat"])))
                questions = load(root / "questions" / (scope + ".json"))
                with np.load(m3 / "cache" / (scope + ".npz")) as data:
                    a = data["a"]
                    assert data["digest"].item() == fingerprint(
                        docs, texts(docs, questions)
                    )
                    check(a, len(docs) + len(questions))
                rows = load(entity / "verified" / (scope + ".json"))
                raw = dict(load(root / "inputs" / (scope + ".json")))
                corpus = Corpus([r[0] for r in docs.values()], *clauses(scope, root))
                arcs = load(roles / "graphs" / (scope + ".json"))["isolated"]["arcs"]
                temporal, causal = edges[scope]
                temporal.extend((x, y) for kind, x, y in arcs if kind == "PRECEDES")
                for i in pending.pop(scope):
                    q = questions[i]
                    words, _ = hint(folder, scope, i, q, excerpts(rows[i], raw))
                    base = a[: len(docs)].astype(np.float64) @ a[len(docs) + i].astype(
                        np.float64
                    )
                    span = window(q)
                    if span:
                        base += 0.20 * np.array(
                            [bonuses(mentioned(v[2]), span)[1] for v in docs.values()]
                        )
                    seeds, links = report_trail(rows[i])
                    graphs = [adjacency(temporal + links), adjacency(causal)]
                    _, _, states, stop = loops(
                        pool, corpus, graphs, seeds, base, q, words, joint_limit=16
                    )
                    details = [summarize(x) for x in states]
                    assert [x["state"] for x in details[:4]] == original[scope, i]
                    length = len(states)
                    period = (
                        0 if stop == "limit" else length - 1 - states.index(states[-1])
                    )
                    assert (period == 1) == (stop == "stable")
                    start, _ = reconcile(scope, states[3], 4, apply)
                    end, _ = reconcile(scope, states[-1], length, apply)
                    results.append(
                        {
                            "key": scope,
                            "index": i,
                            "rounds": length,
                            "stop": stop,
                            "period": period,
                            "common4": details[3]["common"],
                            "common_end": details[-1]["common"],
                            "any_joint_hop": int(any(r["joint_hops"] for r in details)),
                            "meet4": len(start),
                            "meet_end": len(end),
                            "retained_turns": len(start & end),
                            "state": details[-1]["state"],
                        }
                    )
                print(scope, flush=True)
    assert not pending and len(results) == 216
    save(out / "limit.csv", results)


if __name__ == "__main__":
    diagnostic(*map(Path, sys.argv[1:]))
