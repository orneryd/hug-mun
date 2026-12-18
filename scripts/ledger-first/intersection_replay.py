"""Replay the frozen query hints against the same private BGE-M3 sources."""

import ast
import json
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from chain_audit import view
from chain_read import fit
from clauses import LIMIT, NOTES, csv_rows
from context_audit import compare
from dual_graph import gate
from intersection_hints import excerpts, hint
from intersection_loop import (
    Corpus,
    adjacency,
    fusion,
    loops,
    reconcile,
    report_trail,
    single,
    summarize,
)
from measure import documents, files, save, sha, unpack
from reader import digest, load
from semantic_read import inputs, retrieve
from semantic_time import BASE, bonuses, clauses, mentioned, pack, window

ARMS = ("A", "B", "C", "once", "independent", "union", "D", "E")
COMPARISONS = (
    [(a, "A") for a in ARMS[1:]]
    + [("D", a) for a in ("B", "C", "once", "independent", "union")]
    + [("E", "D")]
)


def prior():
    root = NOTES / "implicit-time"
    rows = [r for r in csv_rows(root / "packets.csv") if r["arm"] == "dense"]
    rows.extend(
        r
        for r in csv_rows(NOTES / "semantics" / "time-packets.csv")
        if r["arm"] == "range"
    )
    assert len(rows) == 400
    result = defaultdict(dict)
    for r in rows:
        result[r["key"]][int(r["index"])] = r
    return result


def relations():
    edges = defaultdict(lambda: [[], []])
    for r in csv_rows(NOTES / "relations" / "links.csv"):
        kinds = set(r["types"].split("|"))
        for channel, allow in enumerate(({"PRECEDES"}, {"RESULTED_IN", "CAUSED"})):
            if kinds & allow:
                edges[r["key"]][channel].append((r["left"], r["right"]))
    assert [sum(len(x[i]) for x in edges.values()) for i in (0, 1)] == [51, 91]
    return edges


def loop(pool, apply, scope, corpus, edges, row, base, question, words):
    seeds, trails = report_trail(row)
    graphs = [adjacency(edges[0] + trails), adjacency(edges[1])]
    order = np.argsort(-base, kind="stable")
    separate, why, joint, stop = loops(
        pool, corpus, graphs, seeds, base, question, words
    )
    meetings = []
    history = []
    for n, state in enumerate(joint, 1):
        same, verified = reconcile(scope, state, n, apply)
        meetings.append((same, verified))
        history.append(
            {
                "round": n,
                **summarize(state),
                "matched": len(same),
                "verified": len(verified),
            }
        )
    last = joint[-1]
    orders = {
        "A": order,
        "B": single(separate[-1][0], order),
        "C": single(separate[-1][1], order),
        "once": fusion(joint[0], order, meetings[0][0]),
        "independent": fusion(
            separate[-1], order, reconcile(scope, separate[-1], len(separate), apply)[0]
        ),
        "union": fusion(last, order),
        "D": fusion(last, order, meetings[-1][0]),
        "E": fusion(last, order, *meetings[-1]),
    }
    info = {
        "stop": stop,
        "independent_stop": why,
        "rounds": len(joint),
        "independent_rounds": len(separate),
        "rerouted": joint[-1] != separate[-1],
        "seeds": len(seeds),
        "trail_edges": len(trails),
    }
    return orders, history, info


def select(
    pool,
    apply,
    scope,
    root,
    work,
    args,
    m3,
    docs,
    questions,
    indices,
    edges,
    folder,
    experiment=None,
):
    from embed_m3 import check, fingerprint, texts

    with np.load(m3 / "cache" / (scope + ".npz")) as data:
        a = data["a"]
        assert data["digest"].item() == fingerprint(docs, texts(docs, questions))
        check(a, len(docs) + len(questions))
    ctx = inputs(scope, root, work, *args)
    hits = load(root / "runs" / scope / "result.json")
    paths, index = clauses(scope, root)
    rows = [r[0] for r in docs.values()]
    times = [mentioned(r[2]) for r in docs.values()]
    raw = dict(load(root / "inputs" / (scope + ".json")))
    assert set(index) <= set(rows)
    corpus = Corpus(rows, paths, index)
    if experiment is not None:
        experiment.start(scope, corpus, edges)
    results = {}
    for i in indices:
        question = questions[i]
        previous, arms = retrieve(ctx, hits[i]["96"], question)
        startup = arms[BASE]
        for k in set().union(*startup):
            assert all(
                paths[k][col] == previous[k][col]
                for col in ("Turn", "Offset", "Quote", "Next")
            )
        # The same scope-filtered RRF lookup that supplied the hybrid mentions.
        row = ctx[0][0][0][1][digest([question, hits[i]["96"]])]
        words, stamp = hint(folder, scope, i, question, excerpts(row, raw))
        base = a[: len(rows)].astype(np.float64) @ a[len(rows) + i].astype(np.float64)
        span = window(question)
        if span:
            base = base + 0.20 * np.array([bonuses(day, span)[1] for day in times])
        orders, history, info = loop(
            pool, apply, scope, corpus, edges, row, base, question, words
        )
        if experiment is not None:
            orders, history, info = experiment.search(
                pool, apply, row, base, question, words, orders
            )
        by_order = {}
        packets = {}
        tight = {}
        cap = LIMIT
        for arm, order in orders.items():
            key = tuple(int(x) for x in order)
            if key not in by_order:
                positions = pack(
                    paths, startup, (rows[j] for j in order), index, question
                )
                _, chosen, _, size = fit(paths, positions, len, LIMIT)
                if arm == "A":
                    cap = size
                reduced = fit(paths, positions, len, cap)[1] if size > cap else chosen
                by_order[key] = (chosen, reduced)
            packets[arm], tight[arm] = by_order[key]
        if experiment is not None:
            experiment.expand(i, question, packets, tight, cap)
        results[i] = (
            packets,
            tight,
            history,
            info | {"input_hash": stamp, "proposal_hash": digest(words)},
        )
    return paths, results


def replay(
    folder,
    root,
    work,
    dual,
    chain,
    alias,
    identity,
    frames,
    oc,
    beam,
    m3,
    roles,
    out,
    experiment=None,
):
    old = prior()
    edges = relations()
    meta = {r["key"]: r for r in csv_rows(NOTES / "ledger-query" / "datasets.csv")}
    seals = {r["scope"]: r for r in csv_rows(NOTES / "implicit-time" / "inputs.csv")}
    pairs = {"ceiling": [], "matched": []}
    trajectories = []
    audits = []
    src = beam / "sources"
    with ThreadPoolExecutor(max_workers=2) as pool, gate("intersection") as apply:
        for split, path in files(src / "100K/data.parquet", src, src / "10M"):
            for batch in pq.ParquetFile(path).iter_batches(
                batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
            ):
                doc = batch.to_pylist()[0]
                scope = f"{split}-{int(doc['conversation_id']):02}"
                questions = load(root / "questions" / (scope + ".json"))
                controls = old.pop(scope)
                check = meta.pop(scope)
                assert (
                    len(controls) == 4
                    and sha(root / "parsed" / (scope + ".jsonl")) == check["hash"]
                )
                assert sha(root / "inputs" / (scope + ".json")) == check["input_sha"]
                assert sha(root / "runs" / scope / "result.json") == check["reads_sha"]
                assert seals[scope]["questions"] == digest(questions)
                assert seals[scope]["vectors"] == sha(m3 / "cache" / (scope + ".npz"))
                arcs = load(roles / "graphs" / (scope + ".json"))["isolated"]["arcs"]
                edges[scope][0].extend(
                    (x, y) for kind, x, y in arcs if kind == "PRECEDES"
                )
                turns = list(unpack(doc["chat"]))
                paths, results = select(
                    pool,
                    apply,
                    scope,
                    root,
                    work,
                    (dual, chain, alias, identity, frames, oc),
                    m3,
                    documents(turns),
                    questions,
                    sorted(controls),
                    edges[scope],
                    folder,
                    experiment,
                )
                labels = [
                    (cat, q)
                    for cat, bucket in ast.literal_eval(
                        doc["probing_questions"]
                    ).items()
                    for q in bucket
                ]
                assert [q["question"] for _, q in labels] == questions
                for i, (packets, tight, history, info) in results.items():
                    cat, q = labels[i]
                    orig = controls[i]
                    common = {
                        "key": scope,
                        "index": i,
                        "task": cat,
                        "primary": int(orig["primary"]),
                    }
                    trajectories.extend(common | r for r in history)
                    audits.append(common | info)
                    for label, selected in (("ceiling", packets), ("matched", tight)):
                        pair = {
                            a: common | view(a, paths, p, cat, q, turns)
                            for a, p in selected.items()
                        }
                        assert all(
                            str(v) == orig[k]
                            for k, v in pair["A"].items()
                            if k != "arm"
                        ), (scope, i)
                        limit = LIMIT if label == "ceiling" else int(orig["chars"])
                        assert all(r["chars"] <= limit for r in pair.values())
                        if experiment is not None:
                            experiment.check(label, scope, i, pair)
                        pairs[label].append(pair)
                print(scope, flush=True)
    assert not old and not meta and len(audits) == 400
    assert sum(len(x[0]) for x in edges.values()) == 59
    save(out / "rounds.csv", trajectories)
    save(out / "queries.csv", audits)
    stats = {}
    for label, group in pairs.items():
        save(out / (label + ".csv"), [r for p in group for r in p.values()])
        stats[label] = compare(
            group, experiment.comparisons if experiment is not None else COMPARISONS
        )
    (out / "intervals.json").write_text(json.dumps(stats, indent=2) + "\n")


if __name__ == "__main__":
    replay(*map(Path, sys.argv[1:]))
