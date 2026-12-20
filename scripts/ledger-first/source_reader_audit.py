"""Rebuild both requests, checking every excerpt against its original user turn."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

import pyarrow.parquet as pq
from clauses import csv_rows
from measure import documents, files, save, sha, unpack
from reader import digest
from source_reader import ARMS, packets, request


def audit(s, notes, lab):
    prior = notes / "temporal-attention-window/results"
    assert sha(prior / "joint.csv") == csv_rows(prior / "joint-seal.csv")[0]["sha256"]
    links = defaultdict(dict)
    counts = Counter()
    hashes = []
    for n, data, sources, control in packets(s, notes):
        for a in ARMS:
            hashes.append(
                {
                    "name": n,
                    "arm": a,
                    "request": digest(request(data, sources, control, a)),
                }
            )
        if control:
            continue
        scope = n.rsplit("-", 1)[0]
        events = [e for e in data["timeline"] if e]
        assert {str(e["turn"]) for e in events} == set(sources)
        counts["questions"] += 1
        counts["events"] += len(events)
        counts["with_action"] += sum(bool(e["action"]) for e in events)
        counts["with_role"] += sum(e["role"] != "unknown" for e in events)
        counts["with_both_years"] += data["candidate_elapsed_days"] is not None
        counts["excerpts"] += len(sources)
        for t, excerpt in sources.items():
            assert excerpt and excerpt == links[scope].setdefault(int(t), excerpt)
    src = s / "beam-full-2026-12-17/sources"
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat"]
        ):
            r = batch.to_pylist()[0]
            scope = f"{split}-{int(r['conversation_id']):02}"
            docs = documents(list(unpack(r["chat"])))
            for turn, excerpt in links.pop(scope, {}).items():
                orig = docs["u" + str(turn)][2]
                assert excerpt in orig, (scope, turn, len(excerpt), len(orig))
                counts["unique_sources"] += 1
                counts["complete_user_turns"] += orig == excerpt
    assert not links and len(hashes) == 440 and counts["questions"] == 200
    save(lab / "inputs.csv", hashes)
    save(lab / "provenance.csv", [dict(counts)])


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
