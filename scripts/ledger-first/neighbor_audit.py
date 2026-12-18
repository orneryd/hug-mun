"""Offline-only evaluation. The reference dates never enter candidate generation."""

import sqlite3
import sys
from collections import Counter
from contextlib import closing
from pathlib import Path

import numpy as np

from clauses import csv_rows
from clock_dates import STAMP, civil
from leads_luna import LIMIT, dispatch, identity, write
from measure import save, sha
from neighbor_links import tasks
from neighbor_panel import inputs
from neighbor_trial import MAIN, accept, eligible
from observation_audit import verify_scores
from reader import load
from temporal_evaluate import compare


def references(q):
    result = []
    for point in q["time_points"]:
        stamps = list(STAMP.finditer(point))
        if len(stamps) != 1:
            return None
        try:
            result.append(civil(stamps[0][0]))
        except ValueError:
            return None
    return result if len(result) == 2 else None


def dates_audit(lab, prior, base, overlay, notes):
    rows = load(lab / "typed.json")
    baseline = load(prior / "typed.json")[2::3]
    names = list(load(prior / "selected.json")["broad"])
    out = []
    for i, name in enumerate(names):
        scope, index = name.rsplit("-", 1)
        original, updated = [
            load(folder / scope / "rubrics.json")["temporal_reasoning"][int(index) - 1]
            for folder in (base / "data", overlay)
        ]
        assert original["time_points"] == updated["time_points"]
        ref = references(original)
        for arm, r in zip(MAIN, [baseline[i], *rows[3 * i : 3 * i + 3]], strict=True):
            days = [r["dayA"], r["dayB"]]
            complete = all(days)
            assert all(
                not baseline[i]["day" + k] or baseline[i]["day" + k] == r["day" + k]
                for k in "AB"
            )
            assert [r["turn" + k] for k in "AB"] == [
                baseline[i]["turn" + k] for k in "AB"
            ]
            out.append(
                {
                    "name": name,
                    "arm": arm,
                    "days_present": sum(map(bool, days)),
                    "gap": days[1] - days[0]
                    if complete and days[0] <= days[1]
                    else None,
                    "comparable": int(bool(ref)),
                    "match": int(days == ref) if ref else None,
                    "mismatch": int(complete and days != ref) if ref else None,
                    "changed_rubric": int(original != updated),
                }
            )
    save(notes / "ordered.csv", out)
    rng = np.random.default_rng(20261218)
    samples = rng.integers(0, 100, (10000, 100))
    for arm in MAIN:
        subset = [r for r in out if r["arm"] == arm]
        print(
            arm,
            Counter((r["comparable"], r["days_present"], r["match"]) for r in subset),
        )
        control = [
            r for r in out if r["arm"] == ("self" if arm == "near" else "calendar")
        ]
        deltas = np.array(
            [
                (r["match"] or 0) - (b["match"] or 0)
                for r, b in zip(subset, control, strict=True)
            ]
        )
        assert all(
            a.rsplit("-", 1)[0] == b.rsplit("-", 1)[0]
            for a, b in zip(names[::2], names[1::2], strict=True)
        )
        print(
            "change per 200",
            deltas.sum(),
            np.quantile(deltas.reshape(100, 2).sum(1)[samples].sum(1), [0.025, 0.975]),
        )
        cov = [r for r in csv_rows(lab / "coverage.csv") if r["arm"] == arm]
        for field in ("complete", "all_dates"):
            vals = [int(r[field]) for r in cov if r[field] != ""]
            print(field, sum(vals), len(vals))
    groups = load(lab / "votes.json")
    counts = Counter()
    diag = []
    for g in groups:
        if g["name"].startswith("demo-"):
            continue
        counts["partial"] += g["partial"]
        for r in g["rows"]:
            diag.append(
                {
                    "name": g["name"],
                    "side": g["side"],
                    "turn": r["turn"],
                    "offset": r["offset"],
                    "kind": r["kind"],
                    "steps": r["steps"],
                    "vote": r["vote"],
                    "want": r["want"],
                    "witness": int(r["witness"]),
                    "clean": int(r["clean"]),
                    "eligible": int(eligible(r)),
                    "accepted": int(bool(accept(r))),
                    "id": r["key"],
                }
            )
            counts[r["kind"], eligible(r), bool(accept(r))] += 1
    print(counts)
    save(notes / "candidates.csv", diag)


def audit(lab, prior, base, overlay, notes):
    verify_scores(lab, prior, base, overlay, "grades.csv", None, MAIN)
    for file in ("grades.csv", "coverage.csv"):

        def old(folder, file=file):
            return sorted(
                (r["name"], r)
                for r in csv_rows(folder / file)
                if r["arm"] == "calendar"
            )

        assert old(lab) == old(prior)
    compare(lab, MAIN, "calendar")
    queries = tasks(load(lab / "groups.json"))
    readers = {
        identity(v): (k, v)
        for k, v in inputs(lab).items()
        if not (prior / "answers" / (k + ".json")).exists()
    }
    replies = dispatch(lab, queries | {h: v for h, (_, v) in readers.items()}, False)
    for h, (k, _) in readers.items():
        assert load(lab / "answers" / (k + ".json"))["text"] == replies[h]
    for group in load(lab / "votes.json"):
        for r in group["rows"]:
            assert r["vote"] == replies[r["key"]]
    with closing(
        sqlite3.connect((lab / "meter.sqlite").as_uri() + "?mode=ro", uri=True)
    ) as db:
        n, ok, cost = db.execute(
            "select count(*),sum(status='ok'),sum(cost) from calls"
        ).fetchone()
        assert n == ok == len(replies) and 0 < cost <= LIMIT
    usage = {
        "model": "gpt-6-luna",
        "links": len(queries),
        "new_answers": len(readers),
        "meter_usd": cost / 1e6,
        "cap_usd": LIMIT / 1e6,
    }
    print(usage)
    write(notes / "usage.json", usage)
    for file in (
        "grades.csv",
        "coverage.csv",
        "comparisons.csv",
        "decisions.csv",
        "links.csv",
    ):
        (notes / file).write_bytes((lab / file).read_bytes())
    (notes / "neighbor-axioms.txt").write_bytes(
        (lab / "build/neighbor-axioms.txt").read_bytes()
    )
    save(
        notes / "hashes.csv",
        [
            {"file": f, "sha256": sha(lab / f)}
            for f in [
                "groups.json",
                "votes.json",
                "paths.json",
                "typed.json",
                "trace.json",
                "lean.json",
                "cypher.json",
            ]
            + [a + "/packets.json" for a in MAIN]
        ],
    )


if __name__ == "__main__":
    {"dates": dates_audit, "audit": audit}[sys.argv[1]](*map(Path, sys.argv[2:]))
