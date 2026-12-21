"""Freeze excerpts, addresses and field pages before evaluation."""

import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from bound_search import rank
from field_view import FieldReader
from independent_search import terms
from measure import save
from project_rows import project

from paths import ARMS, build, quote, resolve


def page(reader, texts, spans, conflict, order, act, start):
    for pos in order[:96]:
        key = reader.keys[pos]
        text = texts[key]
        x = quote(text, spans[key], int(act[pos]), int(start[pos]), "context")
        row = project(
            text,
            [key, *x],
            spans[key],
            reader.replies[pos] or None,
            conflict.get(key, []),
        )
        row.update(
            episode=reader.episode[key],
            reported_order=int(pos) + 1,
            possible_dates=reader.dates[key],
            decision=None,
        )
        yield row


def run(s, graph, out):
    actions = s / "action-rows-v1/replay"
    prior = s / "parent-paths-v1/replay"
    dest = out / "orders"
    dest.mkdir()
    conflict = json.loads((actions / "disputes.json").read_text())
    totals = Counter()
    with (s / "field-observations-v1/final/fields.jsonl").open() as f:
        for g in map(json.loads, f):
            reader = FieldReader(s / "chain-reader-v1/final/chains", g)
            k = reader.scope
            native = json.loads((graph / "spans" / (k + ".json")).read_text())
            spans = native["spans"]
            raw = json.loads((out / "input" / (k + ".json")).read_text())
            old = json.loads(
                (s / "bound-reader-v1/replay/bound" / (k + ".json")).read_text()
            )
            texts = {r["id"]: r["text"] for r in raw["reports"]}
            ids = reader.keys
            assert list(texts) == ids and set(ids) == spans.keys() and len(ids) >= 24
            queries = [set(terms(q["text"])) for q in raw["questions"]]
            bank = build(ids, texts, spans, queries)
            with np.load(prior / "orders" / (k + ".npz")) as prev:
                assert np.array_equal(prev["walk"], reader.orders["walk"])
                discussion = prev["discussion"]
            records = []
            for arm in ARMS[1:]:
                reader.orders[arm] = np.empty_like(reader.orders["walk"])
            for i, (q, request, guide) in enumerate(
                zip(queries, old["answers"], native["answers"], strict=True)
            ):
                orders, act, start = resolve(reader, i, bank, q, discussion[i])
                assert all(src in conflict[k] for src in guide["held"])
                record = {"fields": {}}
                bag = set()
                for arm, order in orders.items():
                    assert np.array_equal(np.sort(order), np.arange(len(ids)))
                    assert np.array_equal(order[:24], orders["walk"][:24])
                    reader.orders[arm][i] = order
                    bag.update(map(int, order[:96]))
                    result = rank(
                        request["request"],
                        reader.fetch(i, count=96, arm=arm),
                        g["values"],
                        old["frames"],
                    )
                    seq = result["ranking"]["bound"]
                    record["fields"][arm] = seq
                    if arm == "walk":
                        assert seq == request["ranking"]["bound"]
                record["spans"] = {
                    ids[j]: [int(act[j]), int(start[j])] for j in sorted(bag)
                }
                totals.update(queries=1, no_match=int(max(act) < 0))
                for row in page(
                    reader, texts, spans, conflict[k], orders["spread"], act, start
                ):
                    assert row["value"] is row["decision"] is None
                    totals.update(
                        rows=1,
                        unbound=int(row["ordinal"] is None),
                        characters=len(row["quote"]),
                        cues=int(bool(row["cues"])),
                        disputed=int(bool(row["disputes"])),
                        links=len(row["disputes"]),
                    )
                records.append(record)
            (dest / (k + ".json")).write_text(
                json.dumps(records, separators=(",", ":"))
            )
            np.savez(dest / (k + ".npz"), **{arm: reader.orders[arm] for arm in ARMS})
            print(k, flush=True)
    assert totals["queries"] == 2000
    save(out / "flow.csv", [dict(totals)])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
