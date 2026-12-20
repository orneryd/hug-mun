"""Post-score oracle diagnostic only. Never used for retrieval."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pyarrow.parquet as pq
from clauses import csv_rows
from discover import keywords, save, sha
from linkage import affinity, fields
from measure import documents, files, unpack
from prior_score import directed, pair_targets


def stage(x, y):
    if not (x.anchors & y.anchors):
        return 2
    if x.actors and y.actors and x.actors.isdisjoint(y.actors):
        return 3
    if affinity(x, y) is None:
        return 4
    return 5


def audit(s, notes, out, doc):
    base = {r["name"]: r for r in csv_rows(notes / "find-prior/pairs.csv")}
    pri = {r["name"]: r for r in csv_rows(doc / "primary/pairs.csv")}
    assert len(base) == len(pri) == 180
    seals = {r["scope"]: r["sha256"] for r in csv_rows(doc / "primary/seal.csv")}
    # Read only the stored fields for individual reports, never cross conversation scopes.
    records = {}
    with (out / "parsed.jsonl").open() as stream:
        for scope, k, tokens in map(json.loads, stream):
            if k.startswith("u"):
                records[scope, k] = fields(tokens)
    src = s / "beam-full-2026-12-17/sources"
    result = []
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        for block in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            raw = block.to_pylist()[0]
            scope = f"{split}-{int(raw['conversation_id']):02}"
            idx = defaultdict(list)
            turns = list(unpack(raw["chat"]))
            docs = documents(turns)
            for i, t in enumerate(turns, 1):
                idx[t["id"]].append(("u" if t["role"] == "user" else "a") + str(i))
            file = out / "primary/rank" / (scope + ".json")
            assert sha(file) == seals.pop(scope)
            tasks = [
                q
                for qs in ast.literal_eval(raw["probing_questions"]).values()
                for q in qs
            ]
            for j, (q, r) in enumerate(
                zip(tasks, json.loads(file.read_text()), strict=True), 1
            ):
                name = f"{scope}-{j}"
                if name not in base:
                    continue
                b = base[name]
                groups = pair_targets(q["source_chat_ids"], idx)
                hit = directed(r["links"], groups)
                assert hit == int(pri[name]["link"])
                keys = set(r["pool"])
                best = 0
                for newer in groups[1] & keys:
                    for prior in groups[0] & keys:
                        if docs[newer][0] <= docs[prior][0]:
                            continue
                        best = max(best, 1)
                        common = keywords(docs[newer][2]) & keywords(docs[prior][2])
                        if not any(w.isalpha() for w in common):
                            continue
                        best = max(best, 2)
                        for x in records[scope, newer]:
                            for y in records[scope, prior]:
                                best = max(best, stage(x, y))
                assert not hit or best == 5
                reason = [
                    "outside_or_reversed",
                    "no_shared_term",
                    "no_shared_noun",
                    "actor_conflict",
                    "year_conflict",
                    "below_cut",
                ][best]
                result.append(
                    {
                        "name": name,
                        "prior_link": b["link"],
                        "pool_pair": b["pool_pair"],
                        "primary": "linked" if hit else reason,
                        "selected": pri[name]["Joint_2"],
                    }
                )
    assert len(result) == 180 and not seals
    save(out / "missing.csv", result)
    print(Counter(r["primary"] for r in result))
    print(
        Counter(
            r["primary"]
            for r in result
            if r["prior_link"] == "0" and r["pool_pair"] == "1"
        )
    )


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
