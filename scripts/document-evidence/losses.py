"""Offline audit of the historical scored run, with no new judging."""

import ast
import hashlib
import sys
from collections import defaultdict
from pathlib import Path

import pyarrow.parquet as pq
from answer import payload
from arms import pack_events, segment
from clauses import csv_rows
from dual_pack import sources
from finish import digest
from measure import documents, files, save, unpack
from reader import load


def detail(s, notes):
    root = s / "beam-m3-2026-12-17/events/data"
    src = s / "beam-full-2026-12-17/sources"
    scores = {
        (r["split"], int(r["conversation"]), r["category"], int(r["question"])): r
        for r in csv_rows(notes / "beam-m3/events/scores.csv")
    }
    edits = 0
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            row = batch.to_pylist()[0]
            cid = int(row["conversation_id"])
            scope = f"{split}-{cid:02}"
            folder = root / scope
            alt = load(s / "event-spans-v1/corrected" / scope / "rubrics.json")
            blind = load(s / "beam-m3-2026-12-17/data" / scope / "blind.json")
            turns = list(unpack(row["chat"]))
            docs = documents(turns)
            positions = defaultdict(list)
            for j, t in enumerate(turns, 1):
                positions[t["id"]].append(
                    ("u" if t["role"] == "user" else "a") + str(j)
                )
            tasks = [
                (c, j, q)
                for c, qs in ast.literal_eval(row["probing_questions"]).items()
                for j, q in enumerate(qs, 1)
            ]
            for i, ((cat, j, q), prompt, answer) in enumerate(
                zip(
                    tasks,
                    load(folder / "blind.json"),
                    load(folder / "answers.json"),
                    strict=True,
                )
            ):
                score = scores.pop((split, cid, cat, j))
                assert (
                    q["question"]
                    == prompt["question"]
                    == blind[i]["question"]
                    == alt[cat][j - 1]["question"]
                )
                edits += int(alt[cat][j - 1]["rubric"] != q["rubric"])
                assert digest(payload(prompt)) == score["prompt_sha"]
                assert (
                    hashlib.sha256(answer.encode()).hexdigest() == score["answer_sha"]
                )
                ranks = prompt["ranks"]
                rec = {k: segment(docs[k]) for k in ranks}
                assert pack_events(rec, ranks) == prompt["evidence"]
                assert ranks == score["ranks"].split()
                status, refs = sources(q.get("source_chat_ids"), positions)
                shown = set()
                whole = set()
                left = 16000
                for k in ranks:
                    if left < 100:
                        break
                    r = rec[k]
                    parts = " ".join(
                        f"[{kind}] {text}" for _, _, kind, text in r["parts"]
                    )
                    header = f"[Turn {r['turn']} {r['date']}] User: "
                    if left > len(header) + 1:
                        shown.add(k)
                    combined = "".join(x[-1] for x in r["parts"])
                    if len(header + parts) < left and "".join(
                        combined.split()
                    ) == "".join(docs[k][2].split()):
                        whole.add(k)
                    left -= min(left, len(pack_events(rec, [k])) + 1)
                if status != "valid":
                    stage = "unmapped"
                elif not refs <= set(ranks):
                    stage = "outside24"
                elif not refs <= shown:
                    stage = "not_packed"
                elif not refs <= whole:
                    stage = "shortened"
                else:
                    stage = "user_complete"
                yield scope, i, cat, status, refs, stage, float(score["score"])
    assert not scores and edits == 3


def run(s, notes, out):
    groups = defaultdict(list)
    for scope, i, c, status, refs, stage, score in detail(s, notes):
        for k in ("all", c):
            for step in ("total", stage):
                groups[k, step].append(score)
    assert len(groups["all", "total"]) == 2000
    rows = []
    for (k, step), v in sorted(groups.items()):
        unearned = len(v) - sum(v)
        rows.append(
            {
                "category": k,
                "stage": step,
                "n": len(v),
                "mean": round(sum(v) / len(v), 6),
                "full": v.count(1.0),
                "zero": v.count(0.0),
                "lost": round(unearned, 5),
                "share": round(unearned / (2000 - sum(groups["all", "total"])), 6),
            }
        )
    save(out / "losses.csv", rows)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
