"""Evaluate only frozen proposals. Original and correction-v1 use identical answers."""

import sqlite3
import sys
from collections import Counter
from contextlib import closing
from pathlib import Path

import numpy as np

from clauses import csv_rows
from competing import ARMS
from competing_panel import DEMO, NAMES
from leads_luna import LIMIT, dispatch, identity, write
from measure import save, sha
from neighbor_panel import inputs
from observation_audit import verify_scores
from reader import digest, load
from resolve_audit import labels
from temporal_evaluate import compare


def interval(before, after):
    assert before.keys() == after.keys()
    diff = {k: after[k] - v for k, v in before.items()}
    scope = Counter()
    total = Counter()
    for name, x in diff.items():
        key = name.rsplit("-", 1)[0]
        scope[key] += x
        total[key] += 1
    rows = np.array([[scope[k], v] for k, v in sorted(total.items())])
    samples = np.random.default_rng(20261218).integers(
        len(rows), size=(10000, len(rows))
    )
    sums = rows[samples].sum(axis=1)
    lo, hi = np.quantile(100 * sums[:, 0] / sums[:, 1], [0.025, 0.975])
    return {
        "n": len(diff),
        "wins": sum(v > 0 for v in diff.values()),
        "losses": sum(v < 0 for v in diff.values()),
        "low_pp": round(lo, 2),
        "high_pp": round(hi, 2),
    }


def matches(lab, base, notes):
    selected = list(csv_rows(lab / "selection.csv"))
    cov = {(r["name"], r["arm"]): r for r in csv_rows(lab / "coverage.csv")}
    groups = {name: source for name, _, _, source in labels(base)}
    assert len(groups) == 200 and sum(bool(x) for x in groups.values()) == 195
    scores = []
    for row in selected:
        name, arm = row["name"], row["arm"]
        cited = groups[name]
        vals = cov[name, arm]
        assert vals["chars"] == row["chars"] and bool(cited) == (
            vals["status"] == "valid"
        )
        options = [list(map(int, x.split("/"))) for x in row["pairs"].split()]
        correct = [a in cited[0] and b in cited[1] for a, b in options] if cited else []
        scores.append(
            row
            | {
                "complete": vals["complete"],
                "all_dates": vals["all_dates"],
                "top_one": int(any(correct[:1])) if cited else "",
                "top_three": int(any(correct)) if cited else "",
            }
        )
    assert len(scores) == len(cov) == 800
    save(notes / "selection.csv", scores)
    save(notes / "rivals.csv", list(csv_rows(lab / "rivals.csv")))
    summarize(
        scores,
        ["complete", "all_dates", "top_one", "top_three", "preserved"],
        notes / "search.csv",
    )


def summarize(scores, metrics, out, arms=ARMS):
    rows = []
    for field in metrics:
        groups = {
            arm: {
                x["name"]: float(x[field])
                for x in scores
                if x["arm"] == arm and x[field] != ""
            }
            for arm in arms
        }
        for i, arm in enumerate(arms):
            before = arms[max(0, i - 1)]
            after = groups[arm]
            rows.append(
                {
                    "metric": field,
                    "arm": arm,
                    "total": sum(after.values()),
                    "versus": before,
                    **interval(groups[before], after),
                }
            )
    save(out, rows)


def meter(lab, prior, notes, arms, names):
    payloads = inputs(lab, arms, names)
    jobs = {}
    for k, body in payloads.items():
        result = load(lab / "answers" / (k + ".json"))
        assert result["id"] == identity(body)
        old = prior / "answers" / (k + ".json")
        if old.exists():
            assert result == load(old)
        else:
            jobs[result["id"]] = body
    replies = dispatch(lab, jobs, False)
    for k, payload in payloads.items():
        if identity(payload) in replies:
            assert (
                replies[identity(payload)]
                == load(lab / "answers" / (k + ".json"))["text"]
            )
    with closing(
        sqlite3.connect((lab / "meter.sqlite").as_uri() + "?mode=ro", uri=True)
    ) as db:
        n, ok, cost = db.execute(
            "SELECT count(*),sum(status='ok'),sum(cost) FROM calls"
        ).fetchone()
    assert n == ok == len(jobs) and 0 < cost <= LIMIT
    write(
        notes / "usage.json",
        {
            "unique": len(payloads),
            "new": n,
            "model": "gpt-6-luna",
            "meter_usd": cost / 1e6,
            "cap_usd": LIMIT / 1e6,
        },
    )


def scores(lab, prior, base, overlay, notes):
    verify_scores(lab, prior, base, overlay, "grades.csv", None, ARMS)
    verify_scores(lab, prior, base, overlay, "example.csv", DEMO, ARMS)
    compare(lab, ARMS, "milestone")
    for file in ["grades.csv", "example.csv", "comparisons.csv"]:
        save(notes / file, list(csv_rows(lab / file)))
    data = list(csv_rows(lab / "grades.csv"))
    summarize(data, ["original", "corrected"], notes / "reader.csv")
    meter(lab, prior, notes, ARMS, NAMES)
    save(
        notes / "hashes.csv",
        [
            {"path": x, "sha256": sha(lab / x)}
            for x in [
                "coverage.csv",
                "rivals.csv",
                "selection.csv",
                "grades.csv",
                "example.csv",
                *[a + "/packets.json" for a in ARMS],
            ]
        ],
    )
    for arm in ARMS:
        p = load(lab / arm / "packets.json")[DEMO[0]]
        key = digest({k: p[k] for k in ("question", "evidence")})
        print(arm, load(lab / "answers" / (key + ".json"))["text"][:450])


if __name__ == "__main__":
    {"matches": matches, "scores": scores}[sys.argv[1]](*map(Path, sys.argv[2:]))
