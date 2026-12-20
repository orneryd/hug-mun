"""Blind excerpt allocation followed by a conservative source-ID audit."""

import ast
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pyarrow.parquet as pq
from choice_ingest import split
from clauses import csv_rows
from competing_audit import interval
from measure import documents, files, save, unpack
from reader import digest, load

ARMS = ("base", "fair", "user")


def allocate(lengths, fair, left=16000):
    sizes = [0] * len(lengths)
    order = (
        sorted(range(len(lengths)), key=lengths.__getitem__)
        if fair
        else range(len(lengths))
    )
    for j, i in enumerate(order):
        if not fair and left < 100:
            break
        sizes[i] = min(lengths[i], left // (len(lengths) - j) if fair else left)
        left -= sizes[i]
    return sizes


def excerpts(docs, ranks, arm):
    assert arm in ARMS
    assert 0 < len(set(ranks)) == len(ranks) <= 24
    lines = []
    offsets = []
    for k in ranks:
        i, date, user, reply = docs[k]
        prefix = f"[Turn {i} {date}] User: "
        line = prefix + user[:800] + (f"\nAssistant: {reply[:270]}" if reply else "")
        lines.append(line)
        offsets.append(
            (len(prefix), len(prefix) + min(800, len(user)) + len("\nAssistant: "))
        )
    lengths = [len(line) + 1 for line in lines]
    if arm == "user":
        limits = [
            start + min(800, len(docs[k][2])) + 1
            for (start, _), k in zip(offsets, ranks, strict=True)
        ]
        sizes = []
        left = 16000
        for limit in limits:
            take = min(left, limit)
            sizes.append(take)
            left -= take
        if left:
            extra = allocate(
                [a - b for a, b in zip(lengths, sizes, strict=True)], True, left
            )
            sizes = [a + b for a, b in zip(sizes, extra, strict=True)]
    else:
        sizes = allocate(lengths, arm == "fair")
    parts = []
    visible = {}
    assistant = 0
    for k, line, (start, answer), size in zip(
        ranks, lines, offsets, sizes, strict=True
    ):
        if size <= start + 1:
            continue
        text = line[: size - 1]
        parts.append((docs[k][0], text))
        visible[k] = min(max(0, len(text) - start), 800, len(docs[k][2]))
        assistant += max(0, len(text) - answer)
    body = "\n".join(line for _, line in sorted(parts))
    assert len(body) <= 16000
    if arm == "base":
        from audit import pack

        assert body == pack(docs, ranks)
    return body, visible, assistant


def flatten(value):
    if isinstance(value, dict):
        for v in value.values():
            yield from flatten(v)
    elif isinstance(value, list):
        for v in value:
            yield from flatten(v)
    else:
        yield value


def sources(raw, index):
    if raw is None:
        return "absent", set()
    ids = set(flatten(raw))
    if not ids or any(
        isinstance(x, list) and not x
        for x in (raw.values() if isinstance(raw, dict) else raw)
    ):
        return "empty", set()
    if any(not index.get(i) for i in ids):
        return "missing", set()
    if any(len(index[i]) != 1 for i in ids):
        return "ambiguous", set()
    if any(not index[i][0].startswith("u") for i in ids):
        return "nonuser", set()
    return "valid", {index[i][0] for i in ids}


def audit(s, notes, lab):
    src = s / "beam-full-2026-12-17/sources"
    history = {
        (r["split"], int(r["conversation"]), r["category"], int(r["question"])): r
        for r in csv_rows(notes / "beam-m3/hybrid/scores.csv")
    }
    results = []
    for level, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            row = batch.to_pylist()[0]
            cid = int(row["conversation_id"])
            name = f"{level}-{cid:02}"
            turns = list(unpack(row["chat"]))
            docs = documents(turns)
            index = defaultdict(list)
            for i, t in enumerate(turns, 1):
                index[t["id"]].append(("u" if t["role"] == "user" else "a") + str(i))
            tasks = ast.literal_eval(row["probing_questions"])
            qs = [
                (cat, num, q) for cat, g in tasks.items() for num, q in enumerate(g, 1)
            ]
            blind = load(s / "beam-m3-2026-12-17/data" / name / "blind.json")
            first_end = {}
            for j, (record, (cat, num, q)) in enumerate(zip(blind, qs, strict=True), 1):
                ranks = record["ranks"]
                past = history.pop((level, cid, cat, num))
                assert (
                    record["question"] == q["question"]
                    and ranks == past["ranks"].split()
                )
                views = [excerpts(docs, ranks, fair) for fair in ARMS]
                assert record["evidence"] == views[0][0] and len(views[0][0]) == int(
                    past["evidence_chars"]
                )
                status, refs = sources(q.get("source_chat_ids"), index)
                r = {
                    "name": f"{name}-{j}",
                    "category": cat,
                    "status": status,
                    "refs": len(refs),
                    "ranked": int(bool(refs) and refs <= set(ranks)),
                }
                for tag, (text, visible, assistant) in zip(ARMS, views, strict=True):
                    complete = set()
                    whole = set()
                    for k, n in visible.items():
                        if k not in refs:
                            continue
                        if k not in first_end:
                            first_end[k] = next(
                                (
                                    a["end"]
                                    for a in split(docs[k][0], docs[k][2])
                                    if any(c.isalnum() for c in a["text"])
                                ),
                                None,
                            )
                        if first_end[k] and n >= first_end[k]:
                            complete.add(k)
                        if n and n == len(docs[k][2]):
                            whole.add(k)
                    for key, value in {
                        "any": int(bool(complete)),
                        "all": int(bool(refs) and refs <= complete),
                        "whole": int(bool(refs) and refs <= whole),
                        "users": sum(visible.values()),
                        "replies": assistant,
                        "chars": len(text),
                        "digest": digest(text),
                    }.items():
                        r[tag + "_" + key] = value
                assert all(views[2][1].get(k, 0) >= n for k, n in views[0][1].items())
                results.append(r)
    assert not history and len(results) == 2000
    save(lab / "pack-hits.csv", results)
    totals = []
    changes = []
    for cat in ["all"] + sorted({r["category"] for r in results}):
        rows = [r for r in results if cat == "all" or r["category"] == cat]
        stats = Counter(r["status"] for r in rows)
        valid = [r for r in rows if r["status"] == "valid"]
        totals.append(
            dict(
                category=cat,
                n=len(rows),
                over24=sum(r["refs"] > 24 for r in valid),
                **{
                    k: stats[k]
                    for k in (
                        "absent",
                        "empty",
                        "missing",
                        "ambiguous",
                        "nonuser",
                        "valid",
                    )
                },
                **{
                    k: sum(r[k] for r in valid)
                    for k in (
                        "ranked",
                        "base_any",
                        "fair_any",
                        "base_all",
                        "fair_all",
                        "base_whole",
                        "fair_whole",
                        "user_any",
                        "user_all",
                        "user_whole",
                    )
                },
                **{
                    k: sum(r[k] for r in rows)
                    for k in (
                        "base_users",
                        "fair_users",
                        "base_replies",
                        "fair_replies",
                        "user_users",
                        "user_replies",
                    )
                },
            )
        )
        if valid:
            for key in ("any", "all", "whole"):
                for comparator in ARMS[1:]:
                    changes.append(
                        dict(
                            category=cat,
                            arm=comparator,
                            metric=key,
                            **interval(
                                *[
                                    {r["name"]: r[tag + "_" + key] for r in valid}
                                    for tag in ("base", comparator)
                                ]
                            ),
                        )
                    )
    save(lab / "packing.csv", totals)
    save(lab / "packing-pairs.csv", changes)


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
