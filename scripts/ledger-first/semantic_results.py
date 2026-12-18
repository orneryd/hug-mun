"""Compare the sample and full run. Open outcome labels after packet freeze."""

import sqlite3
import sys
from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path

from clauses import csv_rows
from fields_panel import names
from leads_luna import LIMIT, dispatch, identity, write
from measure import save, sha
from neighbor_panel import inputs
from observation_audit import verify_scores
from partial_audit import verify_selection
from reader import load
from request_audit import compare
from semantic_ingest import vote
from semantic_panel import ARMS

PAIRS = [
    ("unverified", "joint"),
    ("rule", "joint"),
    ("split", "joint"),
    ("split", "unverified"),
    ("fields", "joint"),
    ("pool", "joint"),
]


def record_cases(root, notes, votes):
    direct = {r["case"]: r for r in csv_rows(root / "direct.csv")}
    demos = defaultdict(list)
    real = []
    for r in csv_rows(root / "links.csv"):
        assert r["vote"] == (
            vote(votes[r["key"]]) if r["key"] in votes else "unsampled"
        )
        if r["demo"] == "1":
            demos[r["scope"]].append(r)
        else:
            real.append(r)
    out = []
    for r in csv_rows(notes / "fixtures.csv"):
        k = r["case"]
        rows = demos[k]
        assert direct[k]["full_vote"] == vote(votes[direct[k]["key"]])
        out.append(
            {
                **direct[k],
                "target": r["same"],
                "candidate": int(bool(rows)),
                "proposed": int(any(x["vote"] == "S" for x in rows)),
                "rule": int(any(x["rule"] == "True" for x in rows)),
                "joint": int(any(x["joint"] == "True" for x in rows)),
            }
        )
    for t in ("1", "0"):
        cases = [x for x in out if x["target"] == t]
        print(
            "target",
            t,
            len(cases),
            Counter(x["full_vote"] for x in cases),
            {
                k: sum(x[k] for x in cases)
                for k in ("candidate", "proposed", "rule", "joint")
            },
        )
    print(
        "BEAM pairs",
        len(real),
        Counter(r["vote"] for r in real),
        Counter((r["rule"], r["joint"]) for r in real),
    )
    return out


def panel(root, prior, base, overlay, out):
    rows = verify_selection(root, prior, base, out, ARMS)
    by_id = {(r["name"], r["arm"]): r for r in rows}
    panels = {a: load(root / a / "packets.json") for a in ARMS}
    data = {}
    for f, subset, dest in (
        ("grades.csv", None, "panel.csv"),
        ("temporal.csv", names(root), "reader.csv"),
    ):
        verify_scores(root, prior, base, overlay, f, subset, ARMS)
        scores = list(csv_rows(root / f))
        data[f] = {(r["name"], r["arm"]): r for r in scores}
        for item in csv_rows(prior / f):
            if item["arm"] in ARMS[:3]:
                assert data[f][item["name"], item["arm"]] == item
        save(out / f, scores)
        compare(scores, ["original", "corrected"], out, dest, ARMS, PAIRS)
    assert all(data["temporal.csv"][k] == v for k, v in data["grades.csv"].items())
    for n in panels["pool"]:
        ref = panels["unverified"][n]["evidence"]
        for a in ARMS[3:]:
            trace = by_id[n, a]
            assert trace["pairs"] == by_id[n, "fields"]["pairs"]
            actual = panels[a][n]["evidence"]
            assert ref == actual.replace(
                "supported . Other reports:", "unverified. Other reports:"
            )
            assert (actual != ref) == (int(trace["marked"]) > 0)
        for a, b in PAIRS:
            x, y = (data["temporal.csv"][n, k] for k in (a, b))
            if x["packet"] == y["packet"]:
                assert x == y | {"arm": a}
    compare(
        rows,
        ["complete", "all_dates", "top_one", "top_three"],
        out,
        "search.csv",
        ARMS,
        PAIRS,
    )


def audit(lab, prior, base, overlay, notes):
    requests = load(lab / "qualifiers.json")
    extra = set(requests)
    probe = load(lab / "probe.json")
    requests.update(probe)
    for root, out in ((lab, notes / "sample"), (lab / "full", notes)):
        out.mkdir(exist_ok=True)
        jobs = load(root / "jobs.json")
        votes = dispatch(lab, jobs, False)
        summary = record_cases(root, notes, votes)
        save(out / "fixtures-results.csv", summary)
        panel(root, prior, base, overlay, out)
        for f in ("inventory.csv", "links.csv"):
            (out / f).write_bytes((root / f).read_bytes())
        save(
            out / "hashes.csv",
            [
                {"path": f, "sha256": sha(root / f)}
                for f in [
                    "jobs.json",
                    "pairs.json",
                    "selection.csv",
                    "coverage.csv",
                    "grades.csv",
                    "temporal.csv",
                    *[a + "/packets.json" for a in ARMS],
                ]
            ],
        )
        requests.update(jobs)
        payloads = inputs(root, ARMS, names(root))
        for k, v in payloads.items():
            row = load(root / "answers" / (k + ".json"))
            assert row["id"] == identity(v)
            old = prior / "answers" / (k + ".json")
            if old.exists():
                assert row == load(old)
            else:
                requests[identity(v)] = v
                assert (
                    row["text"] == dispatch(lab, {identity(v): v}, False)[identity(v)]
                )
        print("distinct reader inputs", len(payloads))
    sampled = list(csv_rows(lab / "links.csv"))
    full = list(csv_rows(lab / "full/links.csv"))
    for a, b in zip(sampled, full, strict=True):
        assert b["vote"] != "unsampled"
        assert a == b or (
            a["vote"] == "unsampled"
            and a == b | {"vote": "unsampled", "joint": "False"}
        )
    with closing(
        sqlite3.connect((lab / "meter.sqlite").as_uri() + "?mode=ro", uri=True)
    ) as db:
        attempts = db.execute("SELECT name,status,cost FROM calls").fetchall()
    paid = [k for k, status, _ in attempts if status == "ok"]
    cost = sum(c for _, _, c in attempts)
    assert set(paid) == requests.keys() and len(paid) == len(requests) and cost <= LIMIT
    write(
        notes / "usage.json",
        {
            "model": "gpt-6-luna",
            "proposals": len(jobs),
            "new_full_turns": len(extra - jobs.keys()),
            "probe_calls": len(probe),
            "new_answers": len(paid)
            - len(jobs)
            - len(extra - jobs.keys())
            - len(probe),
            "attempts": len(attempts),
            "cap_usd": LIMIT / 1e6,
            "meter_usd": cost / 1e6,
        },
    )
    (notes / "semantic-axioms.txt").write_bytes(
        (lab / "build/semantic-axioms.txt").read_bytes()
    )


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
