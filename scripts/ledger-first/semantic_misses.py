"""Post hoc upper bounds for missed updates. Never imported by retrieval."""

import ast
import json
import sys
from pathlib import Path

import pyarrow.parquet as pq
from chain_read import fit
from clause_support import value_flags
from clauses import LIMIT, NOTES, csv_rows
from measure import files, save, unpack
from promotion import stream
from reader import digest, load
from semantic_read import inputs, retrieve


def inspect(work, root, dual, chain, alias, prior, frames, oc, beam, out):
    updates = {
        (r["key"], int(r["index"])): r
        for r in csv_rows(work / "coverage.csv")
        if r["arm"] == "semantic_joint" and r["visible"] != ""
    }
    folder = (work / "previous" / "previous" / "previous").resolve() / "inputs"
    metadata = {r["key"]: r for r in csv_rows(NOTES / "ledger-query" / "datasets.csv")}
    results = []
    src = beam / "sources"
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            doc = batch.to_pylist()[0]
            key = f"{split}-{int(doc['conversation_id']):02}"
            indices = sorted(i for k, i in updates if k == key)
            if not indices:
                continue
            turns = list(unpack(doc["chat"]))
            questions = [
                q
                for bucket in ast.literal_eval(doc["probing_questions"]).values()
                for q in bucket
            ]
            data = load(folder / (key + ".json"))
            roles = load(work / "graphs" / (key + ".json"))["roles"]
            quotes = {
                f"e{m['turn']}.{e['offset']}": (m["turn"], e["offset"], e["quote"])
                for m in data["messages"]
                for e in m["events"]
            }
            values = {
                obs["source"]: attr["value"]
                for obs, attr in stream(data, root, prior, metadata[key])
                if attr["explicitValue"]
            }
            assert values.keys() == roles.keys()
            source = dict(load(root / "inputs" / (key + ".json")))
            clauses = []
            with (root / "parsed" / (key + ".jsonl")).open() as f:
                for line in f:
                    r = json.loads(line)
                    t, offset = r["src"], r["start"]
                    clauses.append((t, offset, source[t][offset : r["stop"]]))
            pools = {
                "original": [(t, 0, v) for t, v in source.items()],
                "parsed": clauses,
                "all_events": list(quotes.values()),
                "classified_text": [quotes[k] for k in roles],
                "classified_values": [(*quotes[k][:2], values[k]) for k in roles],
                "exact_values": [
                    (*quotes[k][:2], values[k])
                    for k, role in roles.items()
                    if role == "E"
                ],
            }
            ctx = inputs(key, root, work, dual, chain, alias, prior, frames, oc)
            hits = load(root / "runs" / key / "result.json")
            for i in indices:
                q = questions[i]
                assert q["question"] == load(root / "questions" / (key + ".json"))[i]
                existing = updates.pop((key, i))
                row = {
                    "scope": key,
                    "index": i,
                    "required": int(existing["required"]),
                    "visible": int(existing["visible"]),
                }
                paths, arms = retrieve(ctx, hits[i]["96"], q["question"])
                body, chosen, _, _ = fit(paths, arms["semantic_joint"], len, LIMIT)
                assert digest(body) == existing["evidence_sha"]

                def records(keys, paths=paths):
                    return [
                        (paths[k]["Turn"], paths[k]["Offset"], paths[k]["Quote"])
                        for k in keys
                    ]

                packed = records(chosen)
                pools["uncapped"] = records(set().union(*arms["semantic_joint"]))
                pools["with_events"] = packed + pools["all_events"]
                pools["with_classified"] = packed + pools["classified_text"]
                for name, pool in pools.items():
                    check = value_flags(q, turns, pool, [], [])
                    assert row["required"] == check["required"] > 0
                    row[name] = check["fields"]
                assert row["original"] == 1
                results.append(row)
            print(key, flush=True)
    assert not updates and len(results) == 164
    save(out / "updates.csv", results)


if __name__ == "__main__":
    inspect(*map(Path, sys.argv[1:]))
