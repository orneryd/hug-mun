"""Freeze visible evidence and gated decisions without scoring keys."""

import re
import sys
from collections import defaultdict
from itertools import pairwise
from pathlib import Path

from agreement_routes import possible, shortest
from clauses import csv_rows
from client import DB
from endpoint_refs import fragments
from independent_gate import evaluate, follow, ledger, resolve
from measure import save, sha
from neighbor_trial import proof
from parallel_search import combine, passage, verify
from reader import digest, load
from specialist_extract import fictional


def tracks(text, active):
    # An unpositioned tag substring is only a lead. No exclusions for missing tags.
    terms = re.findall(r"\b(?=[A-Z0-9]*[A-Z])(?=[A-Z0-9]*\d)[A-Z0-9]{2,5}\b", text)
    return [
        uid for uid, tag in active.items() if not terms or any(t in tag for t in terms)
    ]


def police(base, gn, previous, out):
    reports, spec = fictional(gn)
    inputs = {
        x["id"]: x for x in csv_rows(base / "police/full/output/checked-timeline.csv")
    }
    controls = {(x["report"], x["arm"]): x for x in csv_rows(previous / "routes.csv")}
    checks = []
    rows = []
    dist = shortest(spec["minimum_minutes_undirected"])
    anchors = spec["anchors"]
    final = max([a[-1] for a in anchors] + [int(r["received"]) for r in reports])
    for r in reports:
        uid = r["id"]
        for cut, at in (("arrival", int(r["received"])), ("final", final)):
            active = {k: tag for k, tag, _, _, t in anchors if t <= at}
            assert len(active) <= 3
            names = {k: i for i, k in enumerate(sorted(active), 1)}
            reverse = {v: k for k, v in names.items()}
            prior = controls[uid, cut]
            left = tracks(r["text"], active)
            right = possible(inputs[uid], anchors, dist, at, True)
            assert (right if right is not None else ["unknown"]) == prior[
                "lead"
            ].split()
            feasible = prior["feasible"].split()
            for arm in ("whole", "luna", "parallel"):
                a = [] if arm == "luna" else [names[k] for k in left]
                b = [] if arm == "whole" else [names[k] for k in right or []]
                disagree = bool(arm == "parallel" and a and b and set(a).isdisjoint(b))
                conflict = disagree or (arm != "whole" and right == [])
                pool, choice = combine(
                    a,
                    b,
                    dict.fromkeys(names.values(), 1),
                    checks,
                    slots=3,
                    budget=3,
                    feasible=[names[k] for k in feasible],
                    conflict=conflict,
                )
                reason = (
                    "unknown"
                    if prior["reason"] == "unknown"
                    else "conflict"
                    if conflict or not feasible
                    else "ambiguous"
                    if len(feasible) > 1
                    else "accepted"
                    if choice
                    else "mismatch"
                )
                assert bool(choice) == (reason == "accepted")
                rows.append(
                    {
                        "report": uid,
                        "cut": cut,
                        "arm": arm,
                        "pool": " ".join(reverse[k] for k in pool),
                        "answer": reverse.get(choice, ""),
                        "reason": reason,
                    }
                )
    verify(checks)
    save(out / "vehicles.csv", rows)


def graph(base, lab, panels):
    # Materialize consecutive visible occurrence days. Each context is isolated.
    rows = []
    edges = []
    for panel, (_, _, index) in enumerate(panels, 1):
        days = sorted(
            {
                x["ordinal"]
                for values in index.values()
                for x in values
                if x["occurred"] and x["ordinal"]
            }
        )
        rows.extend({"id": len(rows) + 1, "panel": panel, "day": day} for day in days)
        for a, b in pairwise(rows[-len(days) :] if days else []):
            edges.append({"a": a["id"], "b": b["id"]})
    with DB(base / "ledgerprobe", lab / "days.log") as db:
        db.run(
            "CREATE CONSTRAINT visible_day FOR (n:VisibleDay) REQUIRE n.id IS NODE KEY"
        )
        db.run(
            "CREATE CONSTRAINT day_epoch FOR (n:VisibleDay) REQUIRE temporal.epoch(n.since,n.until) GROUP BY n.id"
        )
        for i in range(0, len(rows), 100):
            db.run(
                "UNWIND $rows AS r CREATE (:VisibleDay {id:r.id,panel:r.panel,since:r.day})",
                {"rows": rows[i : i + 100]},
            )
        for i in range(0, len(edges), 100):
            db.run(
                """UNWIND $rows AS r MATCH (a:VisibleDay {id:r.a}) MATCH (b:VisibleDay {id:r.b})
            WHERE a.panel=b.panel AND a.since<b.since CREATE (a)-[:PRECEDES]->(b)""",
                {"rows": edges[i : i + 100]},
            )
        assert db.run("MATCH (n:VisibleDay) RETURN count(n)") == [[len(rows)]]
        got = db.run(
            "MATCH (a:VisibleDay)-[:PRECEDES]->(b:VisibleDay) RETURN a.panel,a.since,b.since"
        )
        assert sorted(got) == sorted(
            [
                [
                    rows[e["a"] - 1]["panel"],
                    rows[e["a"] - 1]["day"],
                    rows[e["b"] - 1]["day"],
                ]
                for e in edges
            ]
        )
    print(len(rows), "days", len(edges), "edges", flush=True)
    chains = defaultdict(dict)
    for panel, a, b in got:
        chains[panel][a] = b
    return chains


def run(s, notes, base, lab):
    out = lab / "output"
    police(base, notes / "temporal-agreement", notes / "temporal-actions/results", out)
    fields = s / "temporal-fields-v1"
    inventory = {x["scope"]: x for x in csv_rows(fields / "inventory.csv")}
    packets = load(s / "temporal-independent-v1/split/packets.json")
    scope = None
    panels = []
    for r in csv_rows(out / "retrieval.csv"):
        key = r["name"].rsplit("-", 1)[0]
        if scope != key:
            scope = key
            inputs = s / "ledger-first-2026-12-17/inputs" / (scope + ".json")
            store = fields / "store" / inputs.name
            assert (
                sha(inputs) == inventory[key]["input_sha"]
                and sha(store) == inventory[key]["store_sha"]
            )
            raw = dict(load(inputs))
            index, _ = ledger(key, raw, load(store), True)
        turns = list(map(int, r["turns"].split()))
        visible = {i: passage(raw[i]) for i in turns}
        assert digest(list(visible.values())) == r["context"]
        local = {
            i: [x for x in index[i] if x["quote"] in text]
            for i, text in visible.items()
        }
        panels.append((r, turns, local))
    chains = graph(base, lab, panels)
    cases = []
    pred = []
    for panel, (r, turns, local) in enumerate(panels, 1):
        name = r["name"]
        scope = name.rsplit("-", 1)[0]
        refs = fragments(packets[name]["question"])
        row = {
            "name": name,
            "arm": r["arm"],
            "parsed": int(bool(refs)),
            "a": 0,
            "b": 0,
            "steps": 0,
            "days": "",
        }
        if refs:
            a, b = [resolve(scope, ref, turns, local, True)[0] for ref in refs]
            path = follow(a, b, chains[panel])
            checks = evaluate(a, b, path)
            cases.append({"a": a, "b": b, "path": path})
            row.update(
                a=a["turn"] if checks[0] else 0,
                b=b["turn"] if checks[1] else 0,
                steps=len(path),
                days=checks[3] or "",
            )
        pred.append(row)
    assert len(cases) == 664 and proof("Endpoints", cases) == [
        evaluate(**x) for x in cases
    ]
    print(len(cases), "interval checks matched", flush=True)
    save(out / "predictions.csv", pred)
    save(
        out / "frozen.csv",
        [
            {"file": k, "sha256": sha(out / k)}
            for k in ("retrieval.csv", "predictions.csv", "vehicles.csv")
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
