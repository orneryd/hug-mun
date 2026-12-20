"""Evaluate frozen reader choices through isolated NornicDB calendar scenarios."""

import json
import sys
from datetime import date, datetime
from pathlib import Path

from agreement_cypher import write_batches
from choice_chain import chain, distance
from clauses import csv_rows
from client import DB
from event_year import alternatives, clock_reading, consensus, inspect
from measure import save, sha
from recursive_reports import READERS, STUDY
from report_answers import prepare
from specialist_extract import fictional


def walk(prior, lab, paths):
    ledger = {}
    rows = []
    for case, variants in paths.items():
        for k, pair in enumerate(variants):
            scope = f"{case}-{k}"
            ledger[scope] = {"bank": [{"dates": [stamp]} for stamp in pair]}
            for side in (0, 1):
                rows.append({"id": len(rows) + 1, "scope": scope, "side": side})
    with DB(prior / "probe", lab / "calendar.log") as db:
        db.run(
            "CREATE CONSTRAINT scenario_id FOR (a:Assertion) REQUIRE a.uid IS NODE KEY"
        )
        write_batches(
            db,
            """UNWIND $batch AS x CREATE (:Assertion:CalendarHypothesis
          {uid:x.id,scope:x.scope,endpoint:x.side})""",
            rows,
        )
        chain(db, lab, ledger)
        got = db.run("""MATCH (a:CalendarHypothesis)-[:DATED]->(d:Day)
          WHERE a.scope=d.scope RETURN a.uid,d.uid""")
    links = {a: b for a, b in got}
    assert sorted(links) == list(range(1, len(rows) + 1)) and len(got) == len(rows)
    edges = {
        int(r["left"]): (r["scope"], int(r["right"]), int(r["days"]))
        for r in csv_rows(lab / "arcs.csv")
    }
    values = {}
    pos = 1
    for case, variants in paths.items():
        values[case] = []
        for k, (a, b) in enumerate(variants):
            delta = distance(edges, f"{case}-{k}", links[pos], links[pos + 1])
            assert delta == abs((date(*a) - date(*b)).days)
            values[case].append(delta)
            pos += 2
    return values


def police(notes, prior, lab):
    reports, spec = fictional(notes / "temporal-agreement")
    ref = datetime.fromisoformat(spec["reference"])
    minutes = ref.hour * 60 + ref.minute
    movement = {r["report"]: r["qwen"] for r in csv_rows(prior / "reports.csv")}
    assert sha(prior / "fragments.csv") == sha(notes / STUDY / "fragments.csv")
    anchors = {(r["report"], r["cut"]): r for r in csv_rows(prior / "fragments.csv")}
    output = []
    for r in reports:
        for cut in ("arrival", "final"):
            anchor = anchors[r["id"], cut]
            for mode in ("explicit", "bounded"):
                why, tick = clock_reading(
                    r["text"], minutes, int(r["received"]), mode == "bounded"
                )
                output.append(
                    {
                        "report": r["id"],
                        "cut": cut,
                        "mode": mode,
                        "reason": why,
                        "minute": "U" if tick is None else tick,
                        "vehicle": anchor["after"],
                        "status": anchor["status"],
                        "move": movement[r["id"]],
                    }
                )
    assert len(output) == 80
    save(lab / "police.csv", output)


def predict(s, notes, prior, lab):
    for row in csv_rows(notes / STUDY / "answer-seal.csv"):
        assert sha(prior / row["file"]) == row["sha256"]
    original = {
        (r["name"], r["arm"], r["method"]): r
        for r in csv_rows(prior / "answer-decisions.csv")
    }
    audit = []
    cases = []
    checks = []
    paths = {}
    for n, arm, bank, targets, _, _ in prepare(s, notes, prior, STUDY, READERS):
        for method in ("qwen", "first"):
            old = original.pop((n, arm, method))
            stamps = []
            for side, reason, target in zip(
                "ab", ("left", "right"), targets, strict=True
            ):
                idx = int(old[side]) - 1
                state, stamp, counts, refs = inspect(bank, idx, target)
                stamps.append(stamp)
                audit.append(
                    {
                        "name": n,
                        "arm": arm,
                        "method": method,
                        "side": side,
                        "prior": old[reason],
                        "state": state,
                        **counts,
                    }
                )
                years = [bank[j]["dates"][0][0] for j in refs]
                checks.append(
                    {
                        "values": years,
                        "blocked": bool(counts["conflict"])
                        or state in ("role", "uncertain"),
                        "expected": stamp[0] if state == "anchored" else None,
                    }
                )
            key = len(cases)
            paths[key] = alternatives(*stamps) if old["a"] != old["b"] else []
            partial = any(p and not p[0] for p in stamps)
            cases.append((old, partial))
    assert not original and len(cases) == 800
    save(lab / "endpoints.csv", audit)
    values = walk(prior, lab, paths)
    out = []
    for i, (old, partial) in enumerate(cases):
        opts = values[i]
        inferred = consensus(opts)
        anchored = None if partial else inferred
        if old["strict"] != "U":
            assert anchored == int(old["strict"])
        checks.extend(
            [
                {"values": opts, "blocked": blocked, "expected": answer}
                for blocked, answer in [(partial, anchored), (False, inferred)]
            ]
        )
        out.append(
            {
                **{k: old[k] for k in ("name", "arm", "method")},
                "baseline": old["strict"],
                "anchored": "U" if anchored is None else anchored,
                "same_year": "U" if inferred is None else inferred,
                "scenarios": len(opts),
                "distinct": len(set(opts)),
            }
        )
    save(lab / "predictions.csv", out)
    assert len(checks) == 3200
    (lab / "checks.json").write_text(json.dumps(checks))
    police(notes, prior, lab)
    save(
        lab / "seal.csv",
        [
            {"file": f, "sha256": sha(lab / f)}
            for f in (
                "endpoints.csv",
                "predictions.csv",
                "police.csv",
                "chain.csv",
                "dated.csv",
                "arcs.csv",
                "checks.json",
            )
        ],
    )


if __name__ == "__main__":
    predict(*map(Path, sys.argv[1:]))
