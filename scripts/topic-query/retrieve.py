"""Run the question experiment with no benchmark labels or scored positions."""

import json
import sys
from pathlib import Path

import numpy as np
from exchange_reads import nearby
from rank import fill
from reply_score import tables
from span_read import inputs
from window_pack import matrix

from encode import check, projections, signature
from topic import parse


def fusion(a, b):
    """Rank arrays contain source positions, not similarities."""
    scores = np.empty(len(a))
    points = 1 / (61 + np.arange(len(a)))
    scores[a] = points
    scores[b] += points
    return np.argsort(-scores, kind="stable")


def smooth(values, sessions):
    scores = values.astype(float) * 2
    weights = np.full(len(values), 2.0)
    connected = sessions[:-1] == sessions[1:]
    scores[1:] += values[:-1] * connected
    scores[:-1] += values[1:] * connected
    weights[1:] += connected
    weights[:-1] += connected
    return scores / weights


def run(s, notes, vectors, control, out):
    src = s / "claim-anchors-v1/verified"
    archive = tables(src, "exchanges.jsonl")
    live = tables(out, "native.jsonl")
    old = tables(control, "extrapolate.jsonl")
    with (out / "ranked.jsonl").open("x") as dest:
        for k, docs, blind, sims in inputs(s, notes):
            keys = list(docs)
            sessions = np.cumsum([bool(r[1]) for r in docs.values()])
            pairs = json.loads((src / "exchanges" / (k + ".json")).read_text())
            pair = {r["user"]: r["reply"] for r in pairs}
            assert len(pair) == len(pairs) == len(
                set(pair.values())
            ) and pair.keys() <= set(keys)
            unpaired = set(keys) - pair.keys()
            strings = [r["question"] for r in blind]
            with np.load(vectors / (k + ".npz")) as blob, np.load(matrix(s, k)) as db:
                assert blob["digest"].item() == signature(projections(strings))
                a = blob["a"]
                check(a.reshape(-1, 1024), 60)
                vectors_db = db["a"]
                fresh, short, focus = [
                    a[:, i, :] @ vectors_db[:-20].T for i in range(3)
                ]
                drift = np.sum(a[:, 0, :] * vectors_db[-20:], axis=1)
            rows = []
            for i, (q, wide, graph, prior) in enumerate(
                zip(strings, archive.pop(k), live.pop(k), old.pop(k), strict=True)
            ):
                query = parse(q)
                base = np.argsort(-sims[i], kind="stable")
                topic = (
                    base if query.topic == q else np.argsort(-focus[i], kind="stable")
                )
                body = base if query.body == q else np.argsort(-short[i], kind="stable")
                plans = {
                    "original": base,
                    "fresh": np.argsort(-fresh[i], kind="stable"),
                    "format": fusion(base, body),
                    "smooth": np.argsort(
                        -smooth((sims[i] + focus[i]) / 2, sessions), kind="stable"
                    ),
                    "local": np.argsort(-smooth(sims[i], sessions), kind="stable"),
                    "topic": topic,
                    "both": fusion(base, topic),
                }
                record = {
                    "format_change": query.body != q,
                    "term_count": len(query.topic.split()),
                    "original_count": len(q.split()),
                    "cosine": float(drift[i]),
                    "guided": {},
                    "wide": {},
                }
                core = set(wide["back"])
                assert all((u in core) == (r in core) for u, r in pair.items())
                n = min(256, len(pair.keys() - core) // 2)
                for arm, order in plans.items():
                    record["guided"][arm] = fill(
                        keys, set(graph["guided"]), order, nearby(order, len(keys)), 48
                    )
                    added = fill(
                        keys, core | unpaired, order, nearby(order, len(keys)), n
                    )
                    record["wide"][arm] = [v for u in added for v in (u, pair[u])]
                assert record["wide"]["original"] == prior["nearby"]
                keep = core.union(prior["nearby"])
                extra = min(1024, len(pair.keys() - keep) // 2)
                secondary = {
                    arm: plans[arm]
                    for arm in ("original", "topic", "both", "smooth", "local")
                }
                record["follow"] = {}
                for arm, order in secondary.items():
                    more = fill(
                        keys, keep | unpaired, order, nearby(order, len(keys)), extra
                    )
                    record["follow"][arm] = [v for u in more for v in (u, pair[u])]
                rows.append(record)
            print(json.dumps({"scope": k, "answers": rows}), file=dest)
    assert not live and not archive and not old


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
