"""Blind retrieval over checked NornicDB exports. Source pointers cost characters too."""

import json
import sys
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from clauses import csv_rows
from dual_pack import excerpts
from independent_search import fingerprint, terms, texts
from measure import documents, files, save, sha, unpack
from reader import digest, load
from window_pack import matrix

ARMS = ("hybrid", "same24", "wide24", "whole", "compact", "reserve")
LIMIT = 16000


@lru_cache(maxsize=120000)
def bag(text):
    return frozenset(terms(text))


def ranked(bank, keys, question):
    query = bag(question)
    orders = {}
    scores = {}
    for k in keys:
        spans = bank[k]
        scores[k] = [len(bag(x[2]) & query) for x in spans]
        orders[k] = sorted(
            (j for j, x in enumerate(spans) if any(c.isalnum() for c in x[2])),
            key=lambda j: -scores[k][j],
        )
    # A wider pool under a hard turn limit needs a separate selection rule.
    top = sorted(keys, key=lambda k: -max(scores[k], default=0))[:24]
    return orders, top


def take(bank, keys, orders, whole=None, reserved=()):
    """Choose whole slices only, then walk the graph's validated report order."""
    chosen = defaultdict(list)
    remaining = LIMIT
    fixed = set(reserved)
    for k, idx in reserved:
        lo, hi, text = bank[k][idx][:3]
        line = f"[{k}@{lo}:{hi}] {text}\n"
        chosen[k].append((lo, idx, line))
        remaining -= len(line)
    assert len(fixed) == len(reserved) and remaining >= 0
    rounds = 1 if whole is not None else max((len(orders[k]) for k in keys), default=0)
    for j in range(rounds):
        for k in keys:
            if whole is not None:
                text = whole[k]
                lo, hi = 0, len(text)
                idx = -1
            else:
                if len(orders[k]) <= j:
                    continue
                idx = orders[k][j]
                if (k, idx) in fixed:
                    continue
                lo, hi, text = bank[k][idx][:3]
            line = f"[{k}@{lo}:{hi}] {text}\n"
            if len(line) <= remaining:
                remaining -= len(line)
                chosen[k].append((lo, idx, line))
    pointers = {}
    parts = []
    for k in bank:
        if k in chosen:
            chosen[k].sort()
            pointers[k] = (
                [x[1] for x in chosen[k]]
                if whole is None
                else list(range(len(bank[k])))
            )
            parts.extend(x[2] for x in chosen[k])
    body = "".join(parts)
    assert len(body) == LIMIT - remaining and list(pointers) == sorted(
        pointers, key=lambda k: int(k[1:])
    )
    return body, pointers


def select(bank, docs, question, original, extended):
    assert (
        extended[: len(original)] == original
        and len(set(extended)) == len(extended) <= 192
    )
    body, seen, _ = excerpts(docs, original, "base")
    base = {
        k: [j for j, x in enumerate(bank[k]) if x[1] <= seen[k]]
        for k in bank
        if k in seen
    }
    yield "hybrid", body, base
    orders, top = ranked(bank, extended, question)
    for arm, keys in (
        ("same24", original),
        ("wide24", top),
        ("whole", extended),
        ("compact", extended),
    ):
        yield (
            arm,
            *take(
                bank,
                keys,
                orders,
                {k: docs[k][2] for k in keys} if arm == "whole" else None,
            ),
        )

    fixed = [(k, j) for k, v in base.items() for j in v if bank[k][j][5]]
    body, pointers = take(bank, extended, orders, reserved=fixed)
    assert all(j in pointers[k] for k, j in fixed)
    yield "reserve", body, pointers


def inputs(s, notes):
    inv = {
        r["scope"]: r["cache"]
        for r in csv_rows(notes / "temporal-attention-window/results/inventory.csv")
    }
    src = s / "beam-full-2026-12-17/sources"
    for level, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat"]
        ):
            r = batch.to_pylist()[0]
            scope = f"{level}-{int(r['conversation_id']):02}"
            docs = documents(list(unpack(r["chat"])))
            blind = load(s / "beam-m3-2026-12-17/data" / scope / "blind.json")
            assert len(blind) == 20 and sha(matrix(s, scope)) == inv.pop(scope)
            with np.load(matrix(s, scope)) as v:
                assert v["digest"].item() == fingerprint(
                    docs, texts(docs, [x["question"] for x in blind])
                )
                a = v["a"]
                assert len(a) == len(docs) + 20
                sims = a[-20:] @ a[:-20].T
            yield scope, docs, blind, sims
    assert not inv


def get_graph(lab, scope, docs, expected):
    file = lab / "graph" / (scope + ".json")
    assert sha(file) == expected
    key, graph = load(file)
    assert key == digest([(i, s) for i, _, s, _ in docs.values()])
    bank = {"u" + t: xs for t, xs in graph.items()}
    assert list(bank) == list(docs)
    return bank


def run(s, notes, lab):
    graphs = {r["scope"]: r["sha"] for r in csv_rows(lab / "graphs.csv")}
    assert len(graphs) == 101
    out = lab / "view"
    out.mkdir(exist_ok=True)
    seals = []
    original_seals = []
    for scope, docs, blind, sims in inputs(s, notes):
        bank = get_graph(lab, scope, docs, graphs.pop(scope))
        keys = list(docs)
        results = []
        for item, values in zip(blind, sims, strict=True):
            initial = item["ranks"]
            deep = list(
                dict.fromkeys(
                    initial
                    + [keys[j] for j in np.argsort(-values, kind="stable")[:192]]
                )
            )[:192]
            trial = {}
            for arm, body, pointers in select(
                bank, docs, item["question"], initial, deep
            ):
                if arm == "hybrid":
                    assert body == item["evidence"]
                assert len(body) <= LIMIT
                trial[arm] = [len(body), digest(body), pointers]
            results.append(trial)
        path = out / (scope + ".json")
        path.write_text(json.dumps(results))
        seals.append({"scope": scope, "sha": sha(path)})
        first = out / "baseline.tmp"
        first.write_text(
            json.dumps(
                [{k: v for k, v in r.items() if k != "reserve"} for r in results]
            )
        )
        original_seals.append({"scope": scope, "sha": sha(first)})
        first.unlink()
        print(scope, len(bank), flush=True)
    reports = csv_rows(notes / "temporal-agreement/reports.csv")
    docs = {
        "u" + str(i): (i, r["received"], r["text"], "")
        for i, r in enumerate(reports, 1)
    }
    bank = get_graph(lab, "fiction", docs, graphs.pop("fiction"))
    assert not graphs
    cases = []
    for k, r in zip(docs, reports, strict=True):
        for cut in ("arrival", "final"):
            visible = [
                v for v in docs if cut == "final" or int(docs[v][1]) <= int(docs[k][1])
            ]
            for arm, body, pointers in select(
                bank,
                docs,
                "Which vehicle drifted, weaved or crossed the line?",
                visible,
                visible,
            ):
                assert set(pointers) <= set(visible)
                cases.append(
                    {
                        "report": r["id"],
                        "cut": cut,
                        "arm": arm,
                        "chars": len(body),
                        "hash": digest(body),
                        "intact": int(
                            all(
                                pointers.get(v) == list(range(len(bank[v])))
                                for v in visible
                            )
                        ),
                    }
                )
    save(lab / "fiction.csv", cases)
    save(lab / "views.csv", seals)
    check = lab / "initial"
    check.mkdir(exist_ok=True)
    save(check / "views.csv", original_seals)
    save(check / "fiction.csv", [x for x in cases if x["arm"] != "reserve"])
    for row in csv_rows(notes / "temporal-event-spans/seal.csv"):
        assert (
            sha((lab if row["file"] == "graphs.csv" else check) / row["file"])
            == row["sha256"]
        )
    save(
        lab / "extended.csv",
        [
            {"file": f, "sha256": sha(lab / f)}
            for f in ("graphs.csv", "views.csv", "fiction.csv")
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
