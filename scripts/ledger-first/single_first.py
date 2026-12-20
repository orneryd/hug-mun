"""Reconstruct the literal user portions of saved Luna ordering requests offline."""

import sys
from contextlib import closing
from pathlib import Path

import pyarrow.parquet as pq

from clauses import csv_rows
from joint_assignment_citations import measure
from measure import documents, files, save, unpack
from reader import load
from role_match_score import records
from timeline_axes import keywords


def conversations(s):
    src = s / "beam-full-2026-12-17/sources"
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat"]
        ):
            raw = batch.to_pylist()[0]
            yield (
                f"{split}-{int(raw['conversation_id']):02}",
                documents(list(unpack(raw["chat"]))),
            )


def visible(item, docs, bank):
    from arms import pack_events, segment

    parts = {k: segment(docs[k]) for k in item["ranks"]}
    assert pack_events(parts, item["ranks"]) == item["evidence"]
    full = {}
    shown = {}
    left = 16000
    for k in item["ranks"]:
        if left < 100:
            break
        r = parts[k]
        pos = len(f"[Turn {r['turn']} {r['date']}] User: ")
        spans = []
        for a, b, kind, text in r["parts"]:
            pos += len(f"[{kind}] ")
            n = min(len(text), max(0, left - 1 - pos))
            assert text == docs[k][2][a:b]
            if n:
                spans.append((a, a + n))
            pos += len(text) + 1
        actual = len(pack_events({k: r}, [k]))
        left -= min(left, actual + 1)
        full[k] = []
        shown[k] = []
        for a, b, text, *_ in bank[k]:
            assert docs[k][2][a:b] == text
            all_terms = keywords(text)
            full[k].append(all_terms)
            chunks = [
                text[max(lo, a) - a : min(b, hi) - a]
                for lo, hi in spans
                if max(lo, a) < min(b, hi)
            ]
            shown[k].append(keywords(" ".join(chunks)) & all_terms)
    return full, shown


def audit_first(s, base, packets, out):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "beam-full"))
    from answer import payload
    from finish import Cache

    root = s / "beam-m3-2026-12-17/events"
    old = {(r["name"], int(r["item"])): r for r in csv_rows(out / "audit.csv")}
    rows = []
    corpora = conversations(s)
    last = None
    cache = Cache(root)
    with closing(cache.conn):
        for name, cat, width, _, _, bank, _, groups, targets in records(
            s, base, packets
        ):
            if width != 192 or cat != "event_ordering":
                continue
            scope, number = name.rsplit("-", 1)
            if scope != last:
                last, docs = next(corpora)
                assert scope == last
                folder = root / "data" / scope
                blind = load(folder / "blind.json")
                answers = load(folder / "answers.json")
            i = int(number) - 1
            item = blind[i]
            assert cache.complete(f"{scope}-{i:02}-answer", payload(item)) == answers[i]
            full, shown = visible(item, docs, bank)
            for j, y in enumerate(targets, 1):
                r = old.pop((name, j))
                a, b = [measure(groups, [y], table, True)[1] for table in (full, shown)]
                assert int(r["graph"]) >= a >= b
                rows.append(
                    {
                        "name": name,
                        "item": j,
                        "matched": r["matched"],
                        "graph": r["graph"],
                        "selected": a,
                        "shown": b,
                    }
                )
    assert not old and len(rows) == 1536 and next(corpora, None) is None
    save(out / "first.csv", rows)


if __name__ == "__main__":
    audit_first(*map(Path, sys.argv[1:]))
