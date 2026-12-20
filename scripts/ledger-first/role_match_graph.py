"""Provisional role frames, connected to visible excerpts in isolated NornicDB scopes."""

import json
import sys
from collections import defaultdict
from pathlib import Path

from agreement_cypher import write_batches
from clauses import csv_rows
from client import DB
from measure import save, sha
from reader import load
from role_match import METHODS, rank
from role_match_inputs import STUDY, bundles

READ = """MATCH (r:VisibleExcerpt)-[:PROPOSES]->(f:ActionFrame)
WHERE f.since <= $tick AND (f.until IS NULL OR $tick < f.until)
RETURN r.turn,r.lo,r.hi,f.ordinal,f.actor,f.verb,f.patient,f.details"""


def projection(db, views, parsed):
    """Project only shared actions. No pair of unlike actions scores a role bonus."""
    records = {}
    last = 0
    for q, draft, material in views.values():
        actions = {frame[1] for text in [q, *draft] for frame in parsed[text][1]}
        for k, rows in material.items():
            t = int(k[1:])
            last = max(last, t)
            for lo, hi, text in rows:
                for j, frame in enumerate(parsed[text][1]):
                    if frame[1] in actions:
                        records[t, lo, hi, j] = frame
    db.run("CREATE CONSTRAINT frame_key FOR (f:ActionFrame) REQUIRE f.key IS NODE KEY")
    db.run(
        "CREATE CONSTRAINT visibility FOR (f:ActionFrame) REQUIRE temporal.epoch(f.since,f.until) GROUP BY f.key"
    )
    write_batches(
        db,
        """UNWIND $batch AS x
    CREATE (:VisibleExcerpt {turn:x.t,lo:x.lo,hi:x.hi})-[:PROPOSES]->
      (:ActionFrame {key:x.key,since:x.t,ordinal:x.j,actor:x.actor,verb:x.verb,patient:x.patient,details:x.details})""",
        [
            {
                "key": f"{t}/{a}/{b}/{j}",
                "t": t,
                "lo": a,
                "hi": b,
                "j": j,
                "actor": frame[0],
                "verb": frame[1],
                "patient": frame[2],
                "details": json.dumps(frame[3:]),
            }
            for (t, a, b, j), frame in sorted(records.items())
        ],
    )
    answers = defaultdict(list)
    for tick in (last // 2, last):
        got = db.run(READ, {"tick": tick})
        assert len(got) == sum(k[0] <= tick for k in records)
        assert len({tuple(r[:4]) for r in got}) == len(got)
        for t, lo, hi, j, u, v, x, details in sorted(got):
            frame = [u, v, x, *json.loads(details)]
            assert t <= tick and frame == records[t, lo, hi, j]
            if tick == last:
                answers[t, lo, hi].append(frame)
    return answers, len(records)


def lookup(parsed, material):
    return {
        (int(k[1:]), j): parsed.get((int(k[1:]), lo, hi), [])
        for k, rows in material.items()
        for j, (lo, hi, _) in enumerate(rows)
    }


def bundle(notes, s, base, axes, packets, out, parsed, checks):
    baseline = load(packets / "picks.json")
    totals = []
    picks = {}
    for scope, views in bundles(s, notes, base, axes, packets):
        with DB(base / "probe", out / "frames.log") as db:
            linked, n = projection(db, views, parsed)
        for key, (q, draft, mat) in views.items():
            choices, rows = rank(mat, [q, *draft], parsed, lookup(linked, mat))
            if draft:
                assert choices["lexical"][1:] == baseline[key + "_uncertain"]
            checks.extend(rows)
            picks[key] = choices
        print(scope, n, flush=True)
        totals.append(
            {
                "scope": scope,
                "frames": n,
                "packets": len(views),
                "drafts": sum(bool(x[1]) for x in views.values()),
            }
        )
    assert len(picks) == 4000 and sum(t["drafts"] for t in totals) == 468
    save(out / "frames.csv", totals)
    (out / "choices.json").write_text(json.dumps(picks, separators=(",", ":")))


def contrast(notes, base, out, parsed, checks):
    rows = []
    with DB(base / "probe", out / "contrast.log") as db:
        cases = csv_rows(notes / STUDY / "contrasts.csv")
        views = {}
        for i, r in enumerate(cases):
            material = {
                f"u{2 * i + j}": [(0, len(r[k]), r[k])]
                for j, k in enumerate(("first", "second"), 1)
            }
            views[i] = (r["query"], [], material)
        links, _ = projection(db, views, parsed)
        for i, r in enumerate(cases):
            q, _, mat = views[i]
            speakers = {
                2 * i + j: r["scope"] in ("same", k)
                for j, k in enumerate(("first", "second"), 1)
            }
            choices, decisions = rank(mat, [q], parsed, lookup(links, mat), speakers)
            checks.extend(decisions)
            rows.append(
                {
                    "case": r["case"],
                    "eligible": decisions[0][0],
                    **{
                        m: (choices[m][0][0][0] - 2 * i if choices[m][0] else 0)
                        for m in METHODS
                    },
                }
            )
    save(out / "contrasts-run.csv", rows)


def read_cache(out):
    texts = load(out / "texts.json")
    with (out / "parsed.jsonl").open() as f:
        return dict(zip(texts, map(json.loads, f), strict=True))


def run(s, notes, base, axes, packets, windows, out):
    from role_match_reports import reports

    parsed = read_cache(out)
    checks = []
    contrast(notes, base, out, parsed, checks)
    reports(notes, base, windows, out, parsed, checks)
    bundle(notes, s, base, axes, packets, out, parsed, checks)
    (out / "checks.json").write_text(json.dumps(checks, separators=(",", ":")))
    files = [
        "texts.json",
        "parsed.jsonl",
        "choices.json",
        "checks.json",
        "frames.csv",
        "contrasts-run.csv",
        "reports-run.csv",
        "pair-checks.json",
    ]
    save(out / "seal.csv", [{"file": f, "sha256": sha(out / f)} for f in files])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
