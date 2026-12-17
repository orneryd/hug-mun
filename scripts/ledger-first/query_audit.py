"""Offline evaluation. The ranking process receives none of these references."""

import ast
import json
import sys
from pathlib import Path

import pyarrow.parquet as pq
from measure import diagnostic, files, group_sources, ids, save, unpack
from query_trial import ARMS, PART
from reader import digest, load, pack


def vocab(text):
    return set(PART.findall(text.lower()))


def audit(root, base, dest):
    src = base / "sources"
    scores = []
    meta = []
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            row = batch.to_pylist()[0]
            key = f"{split}-{int(row['conversation_id']):02}"
            turns = list(unpack(row["chat"]))
            labels = [
                (cat, q)
                for cat, g in ast.literal_eval(row["probing_questions"]).items()
                for q in g
            ]
            items = load(root / "trial" / key / "result.json")
            orig = load(root / "runs" / key / "result.json")
            texts = load(root / "questions" / (key + ".json"))
            terms = {}
            for line in (root / "parsed" / (key + ".jsonl")).read_bytes().splitlines():
                r = json.loads(line)
                terms.setdefault(r["src"], set()).update(vocab(r["terms"]))
            indexed = set().union(*terms.values())
            differences = 0
            calls = 0
            for i, ((cat, q), trial, initial, text) in enumerate(
                zip(labels, items, orig, texts, strict=True)
            ):
                assert q["question"] == text
                queries = trial["queries"]
                assert tuple(queries) == ARMS
                calls += sum(bool(s) for s in trial["hits"])
                control = queries["control"]
                ref = trial["hits"][control]
                changed = ref != initial["96"]
                differences += int(changed)
                if cat not in ("event_ordering", "knowledge_update"):
                    continue
                if cat == "event_ordering":
                    sources = {
                        int(value[1:])
                        for group in group_sources(q, turns)
                        for opts in group
                        for value in opts
                    }
                else:
                    labels_ = q.get("source_chat_ids")
                    updates = (
                        ids(labels_.get("updated_info"))
                        if isinstance(labels_, dict)
                        else set()
                    )
                    sources = {
                        j
                        for j, t in enumerate(turns, 1)
                        if str(t["id"]) in updates and t["role"] == "user"
                    }
                raw = set().union(*(vocab(turns[x - 1]["content"]) for x in sources))
                in_source = set().union(*(terms.get(x, set()) for x in sources))
                # Exploratory lexical gap at the cited message level. Never used for ranking.
                control_tokens = vocab(control)
                gap = {
                    j
                    for j in sources
                    if control_tokens
                    and not control_tokens & vocab(turns[j - 1]["content"])
                }
                for arm, search in queries.items():
                    extra = set(search.split()) - set(control.split())
                    hits = trial["hits"][search]
                    payload = pack(hits)
                    selected = {f"u{r[0]}" for r in hits[: payload.count("\n")]}
                    status, n, low, high = diagnostic(cat, q, turns, selected)
                    scores.append(
                        {
                            "key": key,
                            "index": i,
                            "task": cat,
                            "arm": arm,
                            "status": status,
                            "groups": n,
                            "hit": low,
                            "upper": high,
                            "extra": len(extra),
                            "indexed": len(extra & indexed),
                            "in_cited_text": len(extra & raw),
                            "in_cited_index": len(extra & in_source),
                            "gap": len(gap),
                            "gap_hits": sum(f"u{j}" in selected for j in gap),
                            "different": int(hits != ref),
                            "rebuild": int(changed),
                            "chars": len(payload),
                            "evidence_sha": digest(payload),
                        }
                    )
            meta.append(
                {
                    "key": key,
                    "calls": calls,
                    "rebuild": differences,
                    "queries": len(items),
                    "read_sha": digest(items),
                }
            )
    assert len(meta) == 100 and len(scores) == 400 * len(ARMS)
    save(dest / "queries.csv", scores)
    save(dest / "query-runs.csv", meta)


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
