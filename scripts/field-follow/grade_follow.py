"""Only sealed rankings reach the evaluator. Report complete sets and paired costs."""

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

from follow import ARMS


def validate(tr, frozen, order, by, keys):
    assert tr["decision"] is None
    assert tr["rows"]["continue"] == frozen[:24]
    assert tr["reports"]["continue"] == list(order[96:120])
    for a in ARMS:
        top = tr["rows"][a]
        extra = tr["reports"][a]
        stop = a == "conditional" and not tr["causes"]
        assert top[:12] == frozen[:12] and len(top) == len(set(top)) == min(
            len(frozen), 12 if stop else 24
        )
        assert set(top) <= set(frozen)
        assert len(extra) == len(set(extra)) == (0 if stop else len(order[96:120]))
        assert not set(extra).intersection(order[:96]) and all(
            0 <= i < len(keys) for i in extra
        )
    assert {i for j in order[:96] for i in by[keys[j]]} == set(frozen)


def bootstrap(history, out):
    rng = np.random.default_rng(20261221)
    keys = [
        (metric, a)
        for metric in ("sources", "original", "corrected", "outside")
        for a in ARMS[1:]
    ]
    samples = np.zeros((5000, len(keys)), dtype=int)
    for part in sorted({k.split("-")[0] for k in history}):
        v = np.array(
            [
                [history[k][key] for key in keys]
                for k in sorted(history)
                if k.split("-")[0] == part
            ]
        )
        samples += v[rng.integers(len(v), size=(5000, len(v)))].sum(axis=1)
    save(
        out / "paired.csv",
        [
            {
                "metric": m,
                "arm": a,
                "change": sum(row[m, a] for row in history.values()),
                "low": np.percentile(samples[:, i], 2.5),
                "high": np.percentile(samples[:, i], 97.5),
            }
            for i, (m, a) in enumerate(keys)
        ],
    )


def score(s, native, out):
    qs = {k: (ts, meta) for k, ts, meta in chats(s, True)}
    fields = defaultdict(Counter)
    page = defaultdict(Counter)
    history = defaultdict(Counter)
    types = defaultdict(Counter)
    with (s / "field-observations-v1/final/fields.jsonl").open() as f:
        for g in map(json.loads, f):
            k = g["scope"]
            name = k + ".json"
            ts, meta = qs.pop(k)
            ids, _ = addresses(ts)
            r = Reader(s / "chain-reader-v1/final/chains", k)
            with np.load(
                s / "distinct-evidence-v1/replay/orders" / (k + ".npz")
            ) as data:
                orders = data["mention"]
            corrected = json.loads(
                (s / "event-spans-v1/corrected" / k / "rubrics.json").read_text()
            )
            tasks = [
                (cat, q, c)
                for cat, rows in ast.literal_eval(meta).items()
                for q, c in zip(rows, corrected[cat], strict=True)
            ]
            traces = json.loads((out / "reads" / name).read_text())
            before = json.loads((native / "ranked" / name).read_text())
            values = g["values"]
            by = defaultdict(list)
            for j, v in enumerate(values):
                by[v[0]].append(j)
            for (cat, q, c), old, tr, order in zip(
                tasks, before, traces, orders, strict=True
            ):
                assert q["question"] == c["question"] and q.get(
                    "source_chat_ids"
                ) == c.get("source_chat_ids")
                frozen = old["arms"]["frozen"]["fields"]
                validate(tr, frozen, order, by, r.keys)
                status, refs = sources(q.get("source_chat_ids"), ids)
                mapped = status in ("valid", "nonuser")
                need = (
                    {ids[x][0] for x in flatten(q["source_chat_ids"])}
                    if mapped
                    else set()
                )
                start = {
                    src for j in order[:96] for src in (r.keys[j], r.replies[j]) if src
                }
                for arm in ARMS:
                    extra = tr["reports"][arm]
                    available = start | {
                        src for j in extra for src in (r.keys[j], r.replies[j]) if src
                    }
                    hit = mapped and need <= available
                    if arm == "continue":
                        ordinary = hit
                    page[arm].update(
                        n=1,
                        mapped=int(mapped),
                        needed=len(need),
                        initial=int(mapped and need <= start),
                        complete=int(hit),
                        address_hit=len(need & available),
                        wins=int(hit and not ordinary),
                        losses=int(ordinary and not hit),
                        added=len(extra),
                        field_rows=len(tr["rows"][arm]),
                        changed=int(extra != tr["reports"]["continue"]),
                        abstention=int(cat == "abstention"),
                        abstention_extra=int(cat == "abstention" and bool(extra)),
                    )
                    history[k]["sources", arm] += int(hit) - int(ordinary)
                    if mapped:
                        types[cat, arm].update(
                            n=1,
                            initial=int(need <= start),
                            complete=int(hit),
                            wins=int(hit and not ordinary),
                            losses=int(ordinary and not hit),
                            addresses=len(need),
                            found=len(need & available),
                        )
                if status != "valid":
                    continue
                possible = {
                    tuple(values[j][3:5]) for src in refs for j in by[src]
                } - literals([q["question"]])

                def found(rows, values=values, refs=refs):
                    return {tuple(values[j][3:5]) for j in rows if values[j][0] in refs}

                initial = found(frozen[:12])
                within = found(frozen)
                for ver, item in (("original", q), ("corrected", c)):
                    target = possible & literals(item["rubric"])
                    if not target:
                        continue
                    for arm in ARMS:
                        take = tr["rows"][arm]
                        got = target & found(take)
                        reached = within | found(
                            j for i in tr["reports"][arm] for j in by[r.keys[i]]
                        )
                        solved = target == got
                        extended = target <= reached
                        if arm == "continue":
                            base = solved
                            ceiling = extended
                        history[k][ver, arm] += int(solved) - int(base)
                        if ver == "original":
                            history[k]["outside", arm] += int(extended) - int(ceiling)
                        fields[ver, arm].update(
                            n=1,
                            target=len(target),
                            initial=int(target <= initial),
                            complete=int(solved),
                            matches=len(got),
                            rows=len(take),
                            wins=int(solved and not base),
                            losses=int(base and not solved),
                            available=int(target <= within),
                            extended=int(extended),
                            stopped=int(arm == "conditional" and not tr["causes"]),
                            stopped_loss=int(
                                arm == "conditional"
                                and not tr["causes"]
                                and base
                                and not solved
                            ),
                            changed=int(take != tr["rows"]["continue"]),
                        )
    assert not qs and len(history) == 100
    for v in ("original", "corrected"):
        b = fields[v, "continue"]
        assert (b["n"], b["target"], b["initial"], b["complete"], b["available"]) == (
            379,
            503,
            330,
            353,
            367,
        )
    b = page["continue"]
    assert (b["n"], b["mapped"], b["initial"], b["complete"], b["abstention"]) == (
        2000,
        1733,
        1211,
        1259,
        200,
    )
    save(out / "sources.csv", [dict(arm=a, **v) for a, v in page.items()])
    save(
        out / "fields.csv",
        [dict(version=ver, arm=a, **v) for (ver, a), v in fields.items()],
    )
    save(
        out / "categories.csv",
        [dict(category=c, arm=a, **v) for (c, a), v in types.items()],
    )
    bootstrap(history, out)


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
