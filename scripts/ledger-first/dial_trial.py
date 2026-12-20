"""Temporary graph and APOC experiment. No reference scores or training calls."""

import sys
from collections import Counter
from pathlib import Path

from activity_vectors import frames
from clauses import csv_rows
from client import DB
from contradiction_trial import records
from dial_index import ingest
from dial_rank import channels, rank
from measure import save, sha
from question_audit import proposals
from reader import digest, load

WRITE = """UNWIND $rows AS r
CREATE (m:DialAction {scope:r.scope,uid:r.uid,frame:r.frame,role:r.role,conditional:r.conditional,
 day:r.day,year:r.year,wording:r.wording,verified:r.verified})
 -[:SUPPORTED_BY]->(:DialSource {turn:r.turn,raw:r.raw}) RETURN count(m)"""
READ = """MATCH (m:DialAction {scope:$scope})-[:SUPPORTED_BY]->(s:DialSource)
RETURN m.uid,m.role,m.conditional,m.day,m.year,m.verified,s.turn,
 apoc.hugmun.channels($first,m.frame),apoc.hugmun.channels($second,m.frame)"""
REVIEW = """MATCH (m:DialAction {scope:$scope})-[:SUPPORTED_BY]->(s:DialSource)
RETURN m.uid,s.turn,s.raw,m.verified"""


def populate(db, scope, bank, raw, sources, locked):
    rows = []
    for j, w in bank.items():
        x, _ = sources["source", digest(w.words)]
        rows.append(
            {
                "uid": j,
                "scope": scope,
                "frame": x.ravel().tolist(),
                "role": w.src["role"],
                "conditional": bool(w.src["condition"]),
                "day": w.src["day"],
                "year": w.src["year"],
                "wording": w.src["wording"],
                "verified": j in locked,
                "turn": w.turn,
                "raw": raw[w.turn],
            }
        )
    for i in range(0, len(rows), 16):
        batch = rows[i : i + 16]
        assert db.run(WRITE, {"rows": batch}) == [[len(batch)]]


def run_beam(db, s, notes, base, sources, queries, models, stats):
    keys = {
        n: digest(words)
        for n, _, words, _ in proposals(
            s / "temporal-independent-v1/split/packets.json",
            notes / "temporal-actions/literal.csv",
        )
    }
    prior = {
        (r["name"], r["side"]): r
        for r in csv_rows(base / "output/decisions.csv")
        if r["arm"] == "prior"
    }
    db.run("CREATE INDEX dial_scope FOR (m:DialAction) ON (m.scope)")
    last = None
    results = []
    for n, scope, ctx, _, bank in records(
        s, notes, base.joinpath("base", *(["prior"] * 6))
    ):
        if scope != last:
            raw = dict(load(s / "ledger-first-2026-12-17/inputs" / (scope + ".json")))
            last = scope
        locked = {
            int(prior[n, k]["uid"]) // 2 for k in "ab" if prior[n, k]["verified"] == "1"
        }
        populate(db, n, bank, raw, sources, locked)
        q = [queries["question", keys[n], k] for k in "ab"]
        got = db.run(
            READ,
            {
                "scope": n,
                "first": q[0].ravel().tolist(),
                "second": q[1].ravel().tolist(),
            },
        )
        table = {r[0]: r[1:] for r in got}
        assert len(table) == len(got) and table.keys() == bank.keys()
        for j, w in bank.items():
            assert table[j][:6] == [
                w.src["role"],
                bool(w.src["condition"]),
                w.src["day"],
                w.src["year"],
                j in locked,
                w.turn,
            ]
        for i, k in enumerate("ab"):
            old = int(prior[n, k]["uid"]) // 2
            wanted = int(prior[n, k]["wanted"])
            roles = {
                j: (
                    0 if not wanted or not r[0] or r[1] else 1 if wanted == r[0] else -1
                )
                for j, r in table.items()
            }
            actual = {j: r[6 + i] for j, r in table.items()}
            vectors = {j: sources["source", digest(w.words)] for j, w in bank.items()}
            ref = {j: channels(q[i], *v) for j, v in vectors.items()}
            valid = {j: bool(q[i].any() and v[0].any()) for j, v in vectors.items()}
            picks = rank(db, actual, ref, roles, old, valid, models, stats)
            results.append(
                dict(
                    name=n, side=k, context=ctx, locked=prior[n, k]["verified"], **picks
                )
            )
        review = db.run(REVIEW, {"scope": n})
        assert len(review) == len(bank)
        for j, t, text, verified in review:
            assert t == bank[j].turn and text == raw[t] and verified == (j in locked)
        stats["source_round_trips"] += len(review)
        if len(results) % 80 == 0:
            print(len(results), "endpoints", flush=True)
    assert len(results) == 400
    return results


def run_reports(db, notes, sources, queries, models, stats):
    from activity_fields import LABELS

    sql = """UNWIND $rows AS r RETURN r.uid,apoc.hugmun.channels(r.query,$frame)"""
    rows = []
    for r in csv_rows(notes / "temporal-agreement/reports.csv"):
        x, y = sources["report", r["id"]]
        q = {i: queries["label", label, "a"] for i, label in enumerate(LABELS, 1)}
        args = [{"uid": i, "query": v.ravel().tolist()} for i, v in q.items()]
        actual = dict(db.run(sql, {"rows": args, "frame": x.ravel().tolist()}))
        ref = {i: channels(v, x, y) for i, v in q.items()}
        picks = rank(
            db,
            actual,
            ref,
            dict.fromkeys(q, 0),
            0,
            dict.fromkeys(q, bool(x[0].any())),
            models,
            stats,
        )
        for cut in ("arrival", "final"):
            rows.append(dict(report=r["id"], cut=cut, **picks))
    return rows


def freeze(s, notes, cache, base, lab):
    out = lab / "output"
    study = notes / "temporal-attention-dials/results"
    seals = {r["file"]: r["sha256"] for r in csv_rows(study / "sealed.csv")}
    models = []
    for name in ("weights.json", "adapted.json"):
        assert sha(out / name) == seals[name]
        models.append(load(out / name)["weights"])
    for r in csv_rows(notes / "temporal-activity-action/results/vector-seal.csv"):
        assert (
            sha((cache if r["file"] == "vectors.csv" else base / "output") / r["file"])
            == r["sha256"]
        )
    sources, queries = frames(s, notes, cache)
    stats = Counter()
    with DB(lab / "probe/db", lab / "plugin-run.log") as db:
        status = ingest(db, sources, models, lab / "plugin-weights.json")
        print(status, flush=True)
        save(out / "events.csv", [status])
        save(
            out / "motion.csv", run_reports(db, notes, sources, queries, models, stats)
        )
        save(
            out / "picks.csv",
            run_beam(db, s, notes, base, sources, queries, models, stats),
        )
    save(out / "checks.csv", [stats])
    save(
        out / "sealed.csv",
        [
            {"file": f, "sha256": sha(out / f)}
            for f in (
                "weights.json",
                "adapted.json",
                "motion.csv",
                "picks.csv",
                "checks.csv",
            )
        ],
    )


if __name__ == "__main__":
    freeze(*map(Path, sys.argv[1:]))
