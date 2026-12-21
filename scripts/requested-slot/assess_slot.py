"""Score sealed warning proposals and their cost. No label reaches the reader."""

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

from read_slot import ARMS, CAPS, state
from removal import mask_effect, tally

METHODS = ("word", *ARMS)


def separation(out, history):
    # Compare the two rates within each length-stratified conversation draw.
    for t in history.values():
        assert t["abstention"] == 2 and t["other"] == 18
    rng = np.random.default_rng(20261221)
    labels = [
        (cap, arm) for cap in CAPS for arm in METHODS if cap == 96 or arm != "word"
    ]
    x = np.zeros((5000, len(labels)), dtype=float)
    for split in sorted({k.split("-")[0] for k in history}):
        keys = sorted(k for k in history if k.split("-")[0] == split)
        values = np.array(
            [
                [
                    history[k][c, a, "abstention"] / 2 - history[k][c, a, "other"] / 18
                    for c, a in labels
                ]
                for k in keys
            ]
        )
        x += values[rng.integers(len(keys), size=(5000, len(keys)))].sum(axis=1)
    assert len(history) == 100
    result = []
    for i, (c, a) in enumerate(labels):
        score = sum(
            v[c, a, "abstention"] / 2 - v[c, a, "other"] / 18 for v in history.values()
        )
        lo, hi = np.percentile(x[:, i], [2.5, 97.5])
        d, e = np.percentile(x[:, i] - x[:, 0], [2.5, 97.5])
        result.append(
            {
                "cap": c,
                "arm": a,
                "spread": round(score, 3),
                "low": round(lo, 3),
                "high": round(hi, 3),
                "delta_low": round(d, 3),
                "delta_high": round(e, 3),
            }
        )
    save(out / "spread.csv", result)


def run(s, out):
    compare = defaultdict(Counter)
    removed = defaultdict(Counter)

    queries = {k: (ts, meta) for k, ts, meta in chats(s, True)}
    totals = defaultdict(Counter)
    history = defaultdict(Counter)
    fields = defaultdict(Counter)
    costs = defaultdict(Counter)
    base = s / "distinct-evidence-v1/replay"
    with (s / "field-observations-v1/final/fields.jsonl").open() as f:
        for g in map(json.loads, f):
            k = g["scope"]
            file = k + ".json"
            ts, meta = queries.pop(k)
            index, table = addresses(ts)
            r = Reader(s / "chain-reader-v1/final/chains", k)
            corrected = json.loads(
                (s / "event-spans-v1/corrected" / k / "rubrics.json").read_text()
            )
            tasks = [
                (cat, q, alt)
                for cat, qs in ast.literal_eval(meta).items()
                for q, alt in zip(qs, corrected[cat], strict=True)
            ]
            rows = json.loads((out / "requests" / file).read_text())
            with np.load(base / "orders" / (k + ".npz")) as data:
                order = data["mention"]
            prior = json.loads((base / "orders" / file).read_text())
            vals = g["values"]
            by_source = defaultdict(set)
            for x in vals:
                by_source[x[0]].add(tuple(x[3:5]))
            for i, ((cat, q, alt), trace, prev) in enumerate(
                zip(tasks, rows, prior, strict=True)
            ):
                assert trace["decision"] is None
                group = "abstention" if cat == "abstention" else "other"
                history[k][group] += 1
                ids = q.get("source_chat_ids")
                assert (
                    ids == alt.get("source_chat_ids")
                    and q["question"] == alt["question"]
                )
                status, refs = sources(ids, index)
                mapped = status in ("valid", "nonuser")
                need = {index[x][0] for x in flatten(ids)} if mapped else set()
                for j, lead, user, held in trace["evidence"]:
                    src, lo, hi, a, b, *_ = lead
                    assert src == (r.keys if user else r.replies)[order[i, j]]
                    assert 0 <= a <= lo < hi <= b <= len(table[src]["content"])
                    assert held == bool(r.challenges.get(r.keys[order[i, j]]))
                label, _ = state(trace, "local", 96)
                if label != "unparsed":
                    compare[group].update(
                        n=1,
                        word=int(prev["flags"]["mention"]["missing"]),
                        local=int(label in ("no_detail", "no_subject")),
                    )
                effect = None
                for cap in CAPS:
                    page = {
                        x
                        for j in order[i, :cap]
                        for x in (r.keys[j], r.replies[j])
                        if x
                    }
                    assert all(
                        t < min(cap, len(order[i]))
                        for t in trace["subjects"]
                        if t < cap
                    )
                    complete = mapped and need <= page
                    if cap == 96 and complete:
                        effect = mask_effect(
                            trace,
                            [(r.keys[j], r.replies[j]) for j in order[i, :cap]],
                            need,
                        )
                        tally(removed["complete"], effect)
                    for arm in METHODS:
                        if arm == "word" and cap != 96:
                            continue
                        if arm == "word":
                            flag = prev["flags"]["mention"]["missing"]
                            label = "lexical" if flag else "clear"
                            hits = []
                        else:
                            label, hits = state(trace, arm, cap)
                            flag = label in ("no_subject", "no_detail")
                        history[k][cap, arm, group] += int(flag)
                        spans = [trace["evidence"][j] for j in hits]
                        srcs = {t[1][0] for t in spans}
                        assert srcs <= page
                        for bucket in ("all", trace["request"]["kind"]):
                            totals[cap, arm, group, bucket].update(
                                n=1,
                                warn=int(flag),
                                unparsed=int(label == "unparsed"),
                                no_subject=int(label == "no_subject"),
                                no_detail=int(label == "no_detail"),
                                offered=int(bool(hits)),
                                multiple_sources=int(len(srcs) > 1),
                                reply_only=int(
                                    bool(spans) and not any(x[2] for x in spans)
                                ),
                                qualifications=int(any(x[1][7] for x in spans)),
                                challenged=int(any(x[3] for x in spans)),
                            )
                        if mapped:
                            costs[cap, arm].update(
                                n=1,
                                complete=int(complete),
                                withheld=int(complete and flag),
                                survives=int(complete and not flag),
                                unparsed_complete=int(complete and label == "unparsed"),
                                lead_in_citation=int(bool(need & srcs)),
                                only_uncited=int(bool(srcs) and not need & srcs),
                                offered=int(bool(srcs)),
                            )
                        if cap != 96 or status != "valid":
                            continue
                        possible = set().union(
                            *(by_source[x] for x in refs)
                        ) - literals([q["question"]])
                        for version, question in [("original", q), ("corrected", alt)]:
                            target = possible & literals(question["rubric"])
                            if not target:
                                continue
                            seen = {
                                tuple(vals[j][3:5])
                                for j in prev["fields"]["mention"][:12]
                                if vals[j][0] in refs
                            } & target
                            direct = {
                                (x[1][5], x[1][6]) for x in spans if x[1][0] in refs
                            } & target
                            ok = seen == target
                            if arm == "local" and ok:
                                tally(removed[version], effect)
                            fields[version, arm].update(
                                n=1,
                                targets=len(target),
                                baseline=int(ok),
                                lost=int(flag and ok),
                                unparsed=int(label == "unparsed"),
                                retained=int(ok and not flag),
                                lost_values=len(seen) if flag else 0,
                                lead_all=int(direct == target),
                                lead_values=len(direct),
                            )
    assert not queries
    save(out / "matched.csv", [dict(group=k, **v) for k, v in compare.items()])
    save(out / "removal.csv", [dict(panel=k, **v) for k, v in removed.items()])
    for ver in ("original", "corrected"):
        assert (
            fields[ver, "local"]["baseline"] == 330 and fields[ver, "local"]["n"] == 379
        )
    assert (
        costs[96, "local"]["complete"] == 1211
        and costs[120, "local"]["complete"] == 1259
    )
    assert totals[96, "word", "abstention", "all"]["warn"] == 135
    assert totals[96, "word", "other", "all"]["warn"] == 1092
    separation(out, history)
    save(
        out / "warnings.csv",
        [
            dict(cap=c, arm=a, group=g, role=b, **v)
            for (c, a, g, b), v in totals.items()
            if b == "all"
        ],
    )
    save(
        out / "roles.csv",
        [
            dict(cap=c, arm=a, group=g, role=b, **v)
            for (c, a, g, b), v in totals.items()
            if b != "all" and a == "local"
        ],
    )
    save(out / "coverage.csv", [dict(cap=c, arm=a, **v) for (c, a), v in costs.items()])
    save(
        out / "fields.csv",
        [dict(version=v, arm=a, **d) for (v, a), d in fields.items()],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
