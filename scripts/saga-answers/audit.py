"""Audit address ranks after sealing. Last relevant position is an oracle diagnostic."""

import ast
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from dialogue_pack import chats
from dual_pack import flatten, sources
from inventory import addresses

ARMS = ["initial", "terms", "fusion", "reply", "int8", "ternary"]


def audit(s, out):
    counts = Counter()
    details = []
    assert len(list((out / "orders").glob("*.npz"))) == 100
    for name, ts, meta in chats(s, True):
        ix, docs = addresses(ts)
        pos = {k: i for i, k in enumerate(docs)}
        updated = json.loads(
            (s / "event-spans-v1/corrected" / name / "rubrics.json").read_text()
        )
        with np.load(out / "orders" / (name + ".npz")) as z:
            qs = [
                (q, b)
                for k, group in ast.literal_eval(meta).items()
                for q, b in zip(group, updated[k], strict=True)
            ]
            assert len(qs) == len(z["operations"]) == 20
            for i, (q, b) in enumerate(qs):
                raw = q.get("source_chat_ids")
                assert (
                    raw == b.get("source_chat_ids") and q["question"] == b["question"]
                )
                status, _ = sources(raw, ix)
                want = (
                    {pos[ix[j][0]] for j in flatten(raw)}
                    if status in ("valid", "nonuser")
                    else set()
                )
                counts[status] += 1
                if not want:
                    continue
                for arm in ARMS:
                    order = z[f"{i}_{arm}"]
                    hits = np.flatnonzero(np.isin(order, list(want))) + 1
                    assert len(hits) == len(want)
                    row = {
                        "scope": name,
                        "question": i,
                        "arm": arm,
                        "n": len(order),
                        "required": len(want),
                        "last": int(hits[-1]),
                        "cleanPrefix": int(hits[-1] == len(hits)),
                    }
                    for k, limit in [
                        ("one", 1),
                        ("five", 5),
                        ("ten", 10),
                        ("twentyFive", 25),
                        ("hundred", 100),
                        ("tenth", (len(order) + 9) // 10),
                    ]:
                        row[k] = int(hits[-1] <= limit)
                        row[k + "Hits"] = int((hits <= limit).sum())
                        row[k + "Read"] = min(len(order), limit)
                    details.append(row)
    print(counts)
    with (out / "details.csv").open("w") as f:
        w = csv.DictWriter(f, fieldnames=list(details[0]))
        w.writeheader()
        w.writerows(details)
    stats = []
    for arm in ARMS:
        rows = [r for r in details if r["arm"] == arm]
        t = {
            k: sum(r[k] for r in rows)
            for k in rows[0]
            if k not in ["scope", "question", "arm"]
        }
        assert (len(rows), t["required"], t["n"]) == (1733, 9894, 5646796)
        stats.append(
            dict(
                arm=arm,
                lists=len(rows),
                median=np.median([r["last"] for r in rows]),
                **t,
            )
        )
        print(
            arm,
            *(
                stats[-1][k]
                for k in [
                    "ten",
                    "tenHits",
                    "twentyFive",
                    "hundred",
                    "tenth",
                    "last",
                    "median",
                    "cleanPrefix",
                ]
            ),
        )
    with (out / "totals.csv").open("w") as f:
        w = csv.DictWriter(f, fieldnames=list(stats[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(stats)
    # Paired, resample whole histories with all their mapped requests.
    per = defaultdict(Counter)
    for r in details:
        per[r["scope"]][r["arm"]] += r["ten"]
    rng = np.random.default_rng(20261222)
    for a, b in [
        ("reply", "initial"),
        ("int8", "reply"),
        ("ternary", "reply"),
        ("fusion", "initial"),
        ("reply", "fusion"),
    ]:
        delta = np.array([v[a] - v[b] for v in per.values()])
        print(
            a,
            b,
            len(delta),
            delta.sum(),
            np.percentile(rng.choice(delta, (10000, len(delta))).sum(1), [2.5, 97.5]),
        )


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
