"""Apply the provisional noun-phrase arm before any joins with answer keys."""

import sys
from pathlib import Path

from answer_gate import pool
from answer_gate import verify as verify_answers
from answer_trial import stage
from clauses import csv_rows
from client import DB
from endpoint_refs import fragments
from event_evidence import resolve
from event_trial import reduce_pool
from group_dispatch import TOKENS
from measure import save, sha
from neighbor_trial import proof
from nominal_plan import compare, extract, ingest, use, verify
from reader import load
from revision_trial import run as revision_run
from specialist_extract import fictional

WRITE = """UNWIND $batch AS b
CREATE (p:PossiblePlan {uid:b.uid,scope:b.scope,topic:b.topic,
    ordinal:b.ordinal,owner:b.owner,peer:b.peer})
CREATE (p)-[:PROPOSES]->(:ReportedDay {origin:b.uid,since:b.since,stamp:b.stamp})"""
READ = """MATCH (p:PossiblePlan)-[:PROPOSES]->(d:ReportedDay)
WHERE d.since <= $cut AND (d.until IS NULL OR $cut < d.until)
RETURN p.uid,p.scope,p.topic,p.ordinal,p.owner,p.peer,d.stamp,d.origin,d.since"""


def materialize(lab, mode, records, plans):
    rows = []
    for uid, plan in plans.items():
        r = records[uid]
        rows.append(
            {
                "uid": uid,
                "scope": r["scope"],
                "topic": plan["topic"],
                "ordinal": plan["ordinal"],
                "owner": plan["owner"],
                "peer": plan["peer"],
                "stamp": plan["stamp"],
                "since": r["turn"],
            }
        )
    with DB(lab / "ledgerprobe", lab / (mode + ".log")) as db:
        db.run(
            "CREATE CONSTRAINT plan_key FOR (p:PossiblePlan) REQUIRE p.uid IS NODE KEY"
        )
        db.run(
            "CREATE CONSTRAINT report_life FOR (d:ReportedDay) REQUIRE temporal.epoch(d.since,d.until) GROUP BY d.origin"
        )
        db.run("CREATE INDEX plan_topic FOR (p:PossiblePlan) ON (p.scope,p.topic)")
        for j in range(0, len(rows), 80):
            db.run(WRITE, {"batch": rows[j : j + 80]})
        for cut in sorted({0, *[r["since"] for r in rows]}):
            read = db.run(READ, {"cut": cut})
            assert sorted(read) == sorted(
                [
                    [
                        r["uid"],
                        r["scope"],
                        r["topic"],
                        r["ordinal"],
                        r["owner"],
                        r["peer"],
                        r["stamp"],
                        r["uid"],
                        r["since"],
                    ]
                    for r in rows
                    if r["since"] <= cut
                ]
            )
    return {
        u: {
            "topic": t,
            "ordinal": o,
            "owner": a,
            "peer": p,
            "stamp": day,
            "span": plans[u]["span"],
        }
        for u, _, t, o, a, p, day, _, _ in read
    }


def expand(q, xs, ref, plans, decided, requests, trace, meta):
    facts = []
    extra = []
    for f in q["facts"]:
        uid = f["id"]
        if uid in plans:
            plan = plans[uid]
            x = compare(plan, ref, q, f, bool(decided or f["checked"]))
            requests.append(x)
            action = use(x)
            trace.append(
                meta
                | {
                    "uid": uid,
                    "lead": int(uid == q["lead"]),
                    "requested": q["role"],
                    "existing": int(f["checked"]),
                    "selected_before": decided,
                    "grounded": int(x["grounded"]),
                    "topic": int(x["topic"]),
                    "context": int(action > 0),
                    "offered": int(action == 2),
                }
            )
            if action == 2:
                f = f | {"value": 0, "role": 4, "checked": True, "matched": True}
                # A provisional claim never displaces a more specific existing match.
                extra.append(
                    {
                        "uid": uid,
                        "event": uid,
                        "role": 4,
                        "stamp": plan["stamp"],
                        "fits": False,
                    }
                )
        facts.append(f)
    # Leave conflicting claims distinct even if the days are the same.
    for i, x in enumerate(extra, start=1):
        x["event"] = max([y["event"] for y in xs], default=0) + i
    return q | {"facts": facts}, xs + extra


def police(base, gn, out, checks):
    cues = {r["id"]: r["cue"] for r in csv_rows(base / "police/full/output/clock.csv")}
    rows = []
    for report in fictional(gn)[0]:
        uid = report["id"]
        tokens = TOKENS.findall(report["text"])
        assert tokens.count(cues[uid]) == 1
        tokens[tokens.index(cues[uid])] = "TARGET"
        # The date value is immaterial to this negative grammar check.
        row = {"report": uid}
        for mode in ("raw", "titles"):
            row[mode] = int(
                bool(extract(" ".join(tokens), 1, mode == "titles", checks))
            )
        rows.append(row)
    assert len(rows) == 20
    save(out / "police.csv", rows)


def run(base, prev, notes, lab):
    out = lab / "output"
    control = lab / "control"
    (control / "output").mkdir(parents=True)
    (control / "ledgerprobe").symlink_to(base / "ledgerprobe")
    checks, requests, trace, summary = [], [], [], []
    records = {r["uid"]: r for r in load(base / "records.json")}
    assert len(records) == 2533
    plans = {"baseline": {}}
    for mode in ("raw", "titles"):
        found = ingest(records.values(), mode == "titles", checks)
        plans[mode] = materialize(lab, mode, records, found)
        assert plans[mode] == found
        for uid, x in sorted(found.items()):
            summary.append(
                {
                    "method": mode,
                    "uid": uid,
                    "ordinal": int(bool(x["ordinal"])),
                    "possessor": int(x["owner"] != "the"),
                    "peer": int(bool(x["peer"])),
                    "year": int(x["stamp"] >= 10000),
                }
            )
    save(out / "phrases.csv", summary)
    gn = notes / "temporal-agreement"
    police(base, gn, out, checks)
    captured = {}

    def observe(name, arm, side, q, xs):
        captured[name, arm, side] = q, xs

    revision_run(
        base,
        notes / "temporal-specialists",
        prev,
        gn,
        notes / "temporal-query-intent",
        notes / "temporal-event-evidence",
        notes / "temporal-participants",
        control,
        observe_pool=observe,
    )
    source = control / "output"
    assert sha(source / "frozen.csv") == sha(
        notes / "temporal-revisions/results/frozen.csv"
    )
    assert len(captured) == 1200
    for name in ("routes.csv", "sightings.csv", "origins.csv"):
        save(out / name, csv_rows(source / name))
    prior = [r for r in csv_rows(source / "decisions.csv") if r["method"] == "reported"]
    packets = load(prev / "split/packets.json")
    trials, results, cases = [], [], []
    for mode, proposals in plans.items():
        for r in prior:
            name, arm = r["name"], r["arm"]
            row = r | {"method": mode}
            refs = fragments(packets[name]["question"]) or ("", "")
            pair = {}
            for side, pos, ref in zip("AB", ("left", "right"), refs, strict=True):
                q, xs = captured[name, arm, side]
                q, xs = expand(
                    q,
                    xs,
                    ref,
                    proposals,
                    int(r["id" + side]),
                    requests,
                    trace,
                    {"method": mode, "name": name, "arm": arm, "side": side},
                )
                updated, _ = reduce_pool(q, xs, True, True, cases)
                row["eligible" + side] = len(pool(updated))
                row["stage" + side] = stage(updated)
                pair[pos] = updated
            trials.append(pair)
            results.append(row)
    assert proof("EventEvidence", cases) == [resolve(**c) for c in cases]
    verify(checks, requests)
    for row, (a, b, v) in zip(results, verify_answers(trials), strict=True):
        for side, uid in zip("AB", (a, b), strict=True):
            old = int(row["id" + side])
            if old != uid:
                assert old == 0 and uid in plans[row["method"]]
                assert (
                    row["role" + side] == "4"
                    and row["stage" + side] == "partial"
                    and not v
                )
            row["id" + side] = uid
        assert not v and not row["elapsed"]
    save(out / "decisions.csv", results)
    assert csv_rows(out / "decisions.csv")[:600] == [
        r | {"method": "baseline"} for r in prior
    ]
    save(out / "trace.csv", trace)
    save(
        out / "frozen.csv",
        [{"file": p.name, "sha256": sha(p)} for p in sorted(out.glob("*.csv"))],
    )
    print(len(checks), "phrase checks", len(requests), "offer checks")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
