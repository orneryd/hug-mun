"""Precompute alternatives from the sealed walk, then load labels for diagnostics."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from assess import interval
from dialogue_pack import chats
from dual_pack import flatten, sources
from grade_units import matches, units
from measure import save
from page import Reader
from parent_rank import rr
from search_chain import permute


def alternatives(walk, segments):
    position = segments[walk]
    tick = np.zeros(len(walk))
    # Compute per-segment counts of earlier members at every original rank.
    occ = Counter()
    for i, p in enumerate(position):
        tick[i] = occ[p]
        occ[p] += 1
    freq = np.bincount(position)
    frac = np.bincount(position[:24], minlength=len(freq))[position] / freq[position]
    base = rr(walk)[walk]

    def adjusted(score):
        return permute(walk[:24], walk[np.argsort(-score, kind="stable")])

    return adjusted(base / (1 + tick)), adjusted(base * (1 + frac))


def seal(s, out):
    dest = out / "episodes"
    dest.mkdir()
    for path in sorted((out / "orders").glob("*.npz")):
        r = Reader(s / "chain-reader-v1/final/chains", path.stem)
        segments = np.array([r.episode[u] for u in r.keys])
        with np.load(path) as f:
            walk = f["walk"]
        assert np.array_equal(walk, r.orders["walk"])
        rows = [alternatives(w, segments) for w in walk]
        spread, focus = [np.stack(group) for group in zip(*rows, strict=True)]
        for arm in (spread, focus):
            assert np.array_equal(arm[:, :24], walk[:, :24]) and np.array_equal(
                np.sort(arm), np.sort(walk)
            )
        np.savez(
            dest / path.name, segments=segments, walk=walk, spread=spread, focus=focus
        )
    assert len(list(dest.glob("*.npz"))) == 100


def score(s, out):
    stats = defaultdict(Counter)
    gaps = defaultdict(Counter)
    delta = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    order = defaultdict(Counter)
    for k, ts, labels in chats(s, True):
        r = Reader(s / "chain-reader-v1/final/chains", k)
        index = defaultdict(list)
        for j, t in enumerate(ts, 1):
            index[t["id"]].append(t["role"][0] + str(j))
        back = {
            x: i
            for i, p in enumerate(zip(r.keys, r.replies, strict=True))
            for x in p
            if x
        }
        tasks = [(c, q) for c, qs in ast.literal_eval(labels).items() for q in qs]
        with np.load(out / "episodes" / (k + ".npz")) as f:
            orders = dict(f)
        seg = orders.pop("segments")
        texts = {
            x["id"]: x["text"]
            for x in json.loads((out / "input" / (k + ".json")).read_text())["reports"]
        }
        rows = json.loads(
            (s / "mention-units-v1/projected" / (k + ".json")).read_text()
        )["rows"]
        for qi, (cat, q) in enumerate(tasks):
            state, refs = sources(q.get("source_chat_ids"), index)
            if state not in ("valid", "nonuser"):
                continue
            need = {back[index[x][0]] for x in flatten(q["source_chat_ids"])}
            visible = set(orders["walk"][qi, :96])
            missed = need - visible
            if missed:
                topics = set(seg[list(visible)])
                overlap = {i for i in missed if seg[i] in topics}
                for name in ("all", cat):
                    gaps[name].update(
                        n=1,
                        missing=len(missed),
                        same_episode=len(overlap),
                        reachable_all=int(missed == overlap),
                        none=int(not overlap),
                        absent_episodes=len({seg[i] for i in missed - overlap}),
                    )
            for cap in (96, 120):
                baseline = int(need <= set(orders["walk"][qi, :cap]))
                for arm, ranking in orders.items():
                    page = set(ranking[qi, :cap])
                    ok = int(need <= page)
                    change = ok - baseline
                    for name in ("all", cat):
                        stats[name, cap, arm].update(
                            n=1,
                            complete=ok,
                            addresses=len(need),
                            hit=len(need & page),
                            wins=int(change > 0),
                            losses=int(change < 0),
                            episodes=len(set(seg[list(page)])),
                        )
                    pair = delta[cap, arm][k]
                    pair[0] += change
                    pair[1] += 1
                    if cat == "event_ordering" and cap == 96:
                        ref = q["rubric"]
                        avail = sorted(refs & {r.keys[i] for i in page})
                        result = matches(ref, units(texts, rows, avail))["passage"]
                        order[arm].update(
                            n=1,
                            items=len(ref),
                            matched=result,
                            complete=int(result == len(ref)),
                        )
    assert (
        stats["all", 96, "walk"]["complete"] == 1198 and order["walk"]["matched"] == 612
    )
    save(
        out / "episode_coverage.csv",
        [dict(group=g, cap=c, arm=a, **v) for (g, c, a), v in stats.items()],
    )
    save(out / "episode_gaps.csv", [dict(group=g, **v) for g, v in gaps.items()])
    save(out / "episode_order.csv", [dict(arm=a, **v) for a, v in order.items()])
    ratios = []
    for (c, a), values in delta.items():
        lo, hi = interval(values)
        ratios.append({"cap": c, "arm": a, "low": lo, "high": hi})
    save(out / "episode_intervals.csv", ratios)


if __name__ == "__main__":
    s, out = map(Path, sys.argv[1:])
    seal(s, out)
    score(s, out)
