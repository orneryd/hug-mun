"""Score only after checking the recorded prediction seal."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from attach_score import compatible, reference
from clauses import csv_rows
from competing_audit import interval
from dial_score import movement_counts
from measure import save, sha
from resolve_audit import labels
from window_pack import CAPS
from window_trial import records


def reports(notes, lab):
    movements = movement_counts(
        notes, csv_rows(lab / "motion.csv"), ["native", "stage2", "off"]
    )
    save(lab / "movement.csv", movements)
    keys = {r["id"]: r for r in csv_rows(notes / "temporal-agreement/routes-key.csv")}
    counts = defaultdict(Counter)
    for r in csv_rows(lab / "controls/distinct.csv"):
        key = keys[r["report"]]
        if r["view"] != "original" or key["id"] != key["origin"]:
            continue
        c = counts[r["cut"]]
        c["n"] += 1
        c["withheld"] += r["answer"] == "0"
        outcome = (
            "correct"
            if key["entity"] == "v" + r["answer"]
            else "wrong"
            if int(r["answer"])
            else r["reason"]
        )
        c[outcome] += 1
    cols = ["n", "correct", "wrong", "ambiguous", "conflict", "unknown", "withheld"]
    assert len(counts) == 2 and all(c["n"] == 18 for c in counts.values())
    save(
        lab / "vehicles.csv",
        [dict(cut=k, **{key: v[key] for key in cols}) for k, v in counts.items()],
    )


def score(s, notes, lab):
    seal = notes / "temporal-attention-window/results/seal.csv"
    assert sha(lab / "seal.csv") == sha(seal)
    for r in csv_rows(seal):
        assert sha(lab / r["file"]) == r["sha256"]
    refs = {
        n: (g, reference(q)) for n, q, _, g in labels(s / "beam-full-2026-12-17") if g
    }
    rows = {(r["name"], r["arm"], r["side"]): r for r in csv_rows(lab / "native.csv")}
    for r in csv_rows(lab / "picks.csv"):
        rows[r["name"], r["arm"], r["side"]].update(r)
    sizes = defaultdict(Counter)
    for r in csv_rows(lab / "windows.csv"):
        tally = sizes[r["arm"]]
        tally["questions"] += 1
        tally["chars"] += int(r["chars"])
        tally["turns"] += len(r["turns"].split())
    hits = []
    pairs = defaultdict(dict)
    totals = defaultdict(Counter)
    for n, arm, bank, _, _ in records(s, notes, lab):
        size = sizes[arm]
        for field in ("bank", "proxy"):
            size[field] += int(rows[n, arm, "a"][field])
        if n not in refs:
            continue
        g, dates = refs[n]
        for i, k in enumerate("ab"):
            row = rows[n, arm, k]
            top = set(map(int, row["order"].split()))
            positive = {
                j
                for j, w in bank.items()
                if w.turn in g[i]
                and compatible([w.src["year"], *divmod(w.src["day"], 100)], dates[i])
            }
            for field in ("mixed", "changed"):
                size[field] += int(row[field])
            assert top <= bank.keys()
            methods = [
                "old",
                "native",
                "on",
                "off",
                "flat",
                "flat5",
                "local",
                "local5",
                "reserve",
            ]
            choices = {a: int(row[a]) for a in methods}
            assert all(not uid or uid in bank for uid in choices.values())
            assert all(
                not choices[a] or choices[a] in top
                for a in ("native", "on", "off", "flat5", "local5")
            )
            for a in ("native", "on", "off", "flat", "local", "local5"):
                choices["fill_" + a] = choices["old"] or choices[a]
            result = {a: int(uid in positive) for a, uid in choices.items()}
            result.update(pool=int(bool(positive)), top=int(bool(top & positive)))
            for a, ok in result.items():
                c = totals[arm, a]
                c["n"] += 1
                c["hits"] += ok
                c["missing"] += not (
                    bank if a == "pool" else top if a == "top" else choices[a]
                )
                if i:
                    pairs[arm, a][n] = ok * hits[-1][a]
            hits.append(dict(name=n, arm=arm, side=k, **result))
    assert len(hits) == 2340 and all(len(v) == 195 for v in pairs.values())
    for a, u, v in [
        ("old", 121, 36),
        ("native", 98, 21),
        ("on", 103, 21),
        ("off", 118, 29),
        ("pool", 288, 126),
        ("top", 211, 71),
    ]:
        assert totals["base", a]["hits"] == u and sum(pairs["base", a].values()) == v
    save(lab / "hits.csv", hits)
    save(
        lab / "scores.csv",
        [
            dict(arm=k, method=a, **c, pairs=sum(pairs[k, a].values()))
            for (k, a), c in totals.items()
        ],
    )
    save(lab / "sizes.csv", [dict(arm=k, **v) for k, v in sizes.items()])
    tests = []

    def test(k, a, l, b):
        x, y = pairs[k, a], pairs[l, b]
        tests.append(
            dict(
                first=k,
                method=a,
                second=l,
                other=b,
                delta=sum(y.values()) - sum(x.values()),
                **interval(x, y),
            )
        )

    for k in CAPS:
        for a, b in [
            ("native", "local"),
            ("native", "local5"),
            ("flat", "local"),
            ("local5", "local"),
            ("old", "fill_local"),
            ("old", "local"),
            ("local5", "reserve"),
        ]:
            test(k, a, k, b)
        if k == "base":
            continue
        for a in ("pool", "top", "native", "on", "off", "local", "fill_local"):
            test("base", a, k, a)
            if k == "deep32":
                test("deep16", a, k, a)
    save(lab / "paired.csv", tests)
    reports(notes, lab)


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
