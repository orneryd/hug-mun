"""Evaluate sealed proposals. The retrieval process has no access to these labels."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from dialogue_pack import chats
from dual_pack import flatten, sources
from inventory import addresses
from measure import save
from measure_fields import literals
from page import Reader

from prefer import ARMS


def audit(s, out):
    queries = {k: (ts, meta) for k, ts, meta in chats(s, True)}
    history = defaultdict(Counter)
    stats = defaultdict(Counter)
    pages = defaultdict(Counter)
    with (s / "field-observations-v1/final/fields.jsonl").open() as f:
        for g in map(json.loads, f):
            k = g["scope"]
            file = k + ".json"
            ts, meta = queries.pop(k)
            ids, _ = addresses(ts)
            r = Reader(s / "chain-reader-v1/final/chains", k)
            with np.load(
                s / "distinct-evidence-v1/replay/orders" / (k + ".npz")
            ) as data:
                seq = data["mention"]
            tasks = [(cat, q) for cat, qs in ast.literal_eval(meta).items() for q in qs]
            corrected = json.loads(
                (s / "event-spans-v1/corrected" / k / "rubrics.json").read_text()
            )
            alt = [
                q for cat, qs in ast.literal_eval(meta).items() for q in corrected[cat]
            ]
            vals = g["values"]
            by_source = defaultdict(set)
            for x in vals:
                by_source[x[0]].add(tuple(x[3:5]))
            traces = json.loads((out / "ranked" / file).read_text())
            for (cat, q), corr, tr, order in zip(tasks, alt, traces, seq, strict=True):
                assert (
                    tr["decision"] is None
                    and q["question"] == corr["question"]
                    and q.get("source_chat_ids") == corr.get("source_chat_ids")
                )
                listed = q.get("source_chat_ids")
                status, refs = sources(listed, ids)
                mapped = status in ("valid", "nonuser")
                need = {ids[x][0] for x in flatten(listed)} if mapped else set()
                first = {
                    src for j in order[:96] for src in (r.keys[j], r.replies[j]) if src
                }
                rankings = tr["arms"]
                for arm in ARMS:
                    ranking = rankings[arm]["fields"]
                    assert sorted(ranking) == sorted(rankings["frozen"]["fields"])
                    more = rankings[arm]["extra"]
                    assert len(set(more)) == len(more) and not set(more) & set(
                        order[:96]
                    )
                    page = first | {
                        src for j in more for src in (r.keys[j], r.replies[j]) if src
                    }
                    if arm == "frozen":
                        frozen = need <= page
                    hit = need <= page
                    pages[arm].update(
                        n=1,
                        mapped=int(mapped),
                        first=int(mapped and need <= first),
                        complete=int(mapped and hit),
                        wins=int(mapped and hit and not frozen),
                        losses=int(mapped and not hit and frozen),
                        abstentions=int(cat == "abstention"),
                        abstentions_with_rows=int(
                            cat == "abstention" and bool(ranking)
                        ),
                        empty=int(not ranking),
                        changed=int(more != rankings["frozen"]["extra"]),
                    )
                    history[k]["sources", arm] += int(mapped and hit) - int(
                        mapped and frozen
                    )
                if status != "valid":
                    continue
                possible = set().union(*(by_source[x] for x in refs)) - literals(
                    [q["question"]]
                )
                for version, item in (("original", q), ("corrected", corr)):
                    target = possible & literals(item["rubric"])
                    if not target:
                        continue
                    for cap in (1, 3, 12, "page"):
                        for arm in ARMS:
                            order_ids = rankings[arm]["fields"]
                            top = order_ids[:cap] if cap != "page" else order_ids
                            found = [
                                j
                                for j in top
                                if vals[j][0] in refs and tuple(vals[j][3:5]) in target
                            ]
                            got = {tuple(vals[j][3:5]) for j in found}
                            hit = got == target
                            if arm == "frozen":
                                baseline = hit
                            if cap == 12:
                                history[k][version, arm] += int(hit) - int(baseline)
                            stats[version, cap, arm].update(
                                n=1,
                                targets=len(target),
                                hits=len(got),
                                complete=int(hit),
                                wins=int(hit and not baseline),
                                losses=int(not hit and baseline),
                                unchanged=int(hit == baseline),
                                rows=len(top),
                                unmatched=len(top) - len(found),
                                duplicate=len(found) - len(got),
                                first_changed=int(
                                    top[:1] != rankings["frozen"]["fields"][:1]
                                ),
                            )
    assert not queries and len(history) == 100
    assert (
        pages["frozen"]["complete"] == 1259
        and pages["frozen"]["first"] == 1211
        and pages["frozen"]["mapped"] == 1733
    )
    for ver in ("original", "corrected"):
        assert (
            stats[ver, 12, "frozen"]["complete"] == 330
            and stats[ver, 12, "frozen"]["n"] == 379
        )
    keys = [
        (metric, arm)
        for metric in ("sources", "original", "corrected")
        for arm in ARMS[1:]
    ]
    rng = np.random.default_rng(20261221)
    diffs = np.zeros((5000, len(keys)), dtype=int)
    for split in sorted({k.split("-")[0] for k in history}):
        v = np.array(
            [
                [history[k][key] for key in keys]
                for k in sorted(history)
                if k.split("-")[0] == split
            ]
        )
        diffs += v[rng.integers(len(v), size=(5000, len(v)))].sum(axis=1)
    save(
        out / "paired.csv",
        [
            {
                "metric": m,
                "arm": a,
                "delta": sum(c[m, a] for c in history.values()),
                "low": np.percentile(diffs[:, i], 2.5),
                "high": np.percentile(diffs[:, i], 97.5),
            }
            for i, (m, a) in enumerate(keys)
        ],
    )
    save(out / "sources.csv", [dict(arm=k, **v) for k, v in pages.items()])
    save(
        out / "fields.csv",
        [dict(version=v, cap=c, arm=a, **d) for (v, c, a), d in stats.items()],
    )


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
