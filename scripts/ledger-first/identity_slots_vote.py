"""Bounded channel voting on masked assertion IDs. Zero means abstention."""

import json
import sys
from collections import Counter
from itertools import product
from pathlib import Path

from agreement_cypher import write_batches
from attach_score import compatible, reference
from clauses import csv_rows
from client import DB
from field_retain import mentions
from identity_slots_dates import STUDY_ID, dates, verify
from identity_slots_score import score
from measure import save, sha
from reader import load
from recursive_reports import READERS
from resolve_audit import labels

VOTE = STUDY_ID + "/vote"
METHODS = ("first", "qwen", "vote", "fallback", "backed")


def quorum(a, b, c):
    if a and a in (b, c):
        return a
    return b if b and b == c else 0


def counts_in_db(prior, lab, groups):
    # A source can be a candidate in both endpoints. Never add their votes together.
    rows = [
        {"key": k, "channel": i, "candidate": v}
        for k, vs in enumerate(groups)
        for i, v in enumerate(vs)
        if v
    ]
    with DB(prior / "probe", lab / "votes.log") as db:
        db.run(
            "CREATE CONSTRAINT endpoint_id FOR (s:Endpoint) REQUIRE s.uid IS NODE KEY"
        )
        write_batches(
            db,
            "UNWIND $batch AS x CREATE (:Endpoint {uid:x.uid})",
            [{"uid": i} for i in range(len(groups))],
        )
        write_batches(
            db,
            """UNWIND $batch AS x MATCH (s:Endpoint {uid:x.key})
          CREATE (s)-[:PROPOSES {channel:x.channel}]->(:Suggestion {candidate:x.candidate})""",
            rows,
        )
        actual = db.run("""MATCH (s:Endpoint)-[r:PROPOSES]->(v:Suggestion)
          RETURN s.uid,v.candidate,count(DISTINCT r.channel)""")
    expected = Counter((r["key"], r["candidate"]) for r in rows)
    assert sorted(actual) == sorted([i, n, c] for (i, n), c in expected.items())
    winners = {k: n for k, n, count in actual if count >= 2}
    result = [winners.get(i, 0) for i in range(len(groups))]
    assert result == [quorum(*vs) for vs in groups]
    return result


def select(notes, prior, root):
    verify(notes, root, "seal.csv")
    lab = root / "vote"
    lab.mkdir()
    rows = csv_rows(root / "picks.csv")
    reports = csv_rows(root / "police.csv")
    assert sha(prior / "reports.csv") == next(
        x["sha256"]
        for x in csv_rows(notes / "temporal-event-requery/answer-seal.csv")
        if x["file"] == "reports.csv"
    )
    movements = {x["report"]: x for x in csv_rows(prior / "reports.csv")}
    groups = [[int(row[k]) for k in ("first", "rank", "qwen")] for row in rows]
    for x in reports:
        r = movements[x["report"]]
        # The subject test can support the grammatical maneuver only when its
        # type is also present in the original literal verifier.
        groups.append(
            [
                int(r["deterministic"]),
                int(x["subject"]) * int(r["deterministic"]),
                int(r["local"]),
            ]
        )
    votes = counts_in_db(prior, lab, groups)
    checks = []
    selected = []
    for r, (a, b, c), v in zip(
        rows, groups[: len(rows)], votes[: len(rows)], strict=True
    ):
        picks = [v, v or a, c if c == v else 0]
        checks.append([a, b, c, *picks])
        selected.append(
            {
                **{k: r[k] for k in ("name", "arm", "side", "first", "qwen")},
                **dict(zip(METHODS[2:], picks, strict=True)),
            }
        )
    for i, r in enumerate(reports, len(rows)):
        # Preserve the original whole-report and selected-span safeguards.
        v = votes[i]
        r["checked"] = v if v == int(r["move"]) else 0
        a, b, c = groups[i]
        checks.append([a, b, c, v, v or a, c if c == v else 0])
    assert len(checks) == 880
    (lab / "votes.json").write_text(json.dumps(checks))
    save(lab / "picks.csv", selected)
    save(lab / "police.csv", reports)
    save(
        lab / "seal.csv",
        [
            {"file": f, "sha256": sha(lab / f)}
            for f in ("picks.csv", "police.csv", "votes.json")
        ],
    )


def ceiling(s, notes, prior, lab):
    counts = []
    shapes = Counter()
    hashes = {
        r["scope"]: r["sha"]
        for r in csv_rows(notes / "temporal-event-spans/graphs.csv")
    }
    saved = {(r["name"], r["arm"]): r for r in csv_rows(lab / "hits.csv")}
    last = None
    for n, q, _, groups in labels(s / "beam-full-2026-12-17"):
        if not groups:
            continue
        scope = n.rsplit("-", 1)[0]
        if scope != last:
            path = prior / "graph" / (scope + ".json")
            assert sha(path) == hashes[scope]
            graph = load(path)[1]
            last = scope
        points = reference(q)
        # Post-score diagnostic only. Do not infer an event from the shape.
        raw = q.get("time_points")
        if not isinstance(raw, list) or len(raw) != 2:
            shapes["not_two_points"] += 1
        else:
            sizes = [len(list(mentions(x))) if isinstance(x, str) else 0 for x in raw]
            if max(sizes) > 1:
                shapes["multiple_dates_in_one_point"] += 1
            else:
                shapes[f"{sum(sizes)}_readable_days"] += 1
        possible = []
        for group, point in zip(groups, points, strict=True):
            possible.append(
                [
                    ((t, a), len(dates) == 1, bool(stamp[0]))
                    for t in group
                    for a, _, _, _, _, dates in graph[str(t)]
                    for stamp in dates
                    if compatible(stamp, point)
                ]
            )
        pairs = [(a, b) for a, b in product(*possible) if a[0] != b[0]]
        singles = [(a, b) for a, b in pairs if a[1] and b[1]]
        for arm in READERS:
            row = saved[n, arm]
            assert int(row["short"]) <= int(row["visible"]) <= int(bool(singles))
            counts.append(
                {
                    "name": n,
                    "arm": arm,
                    "points": int(all(points)),
                    "any": int(bool(pairs)),
                    "single": int(bool(singles)),
                    "full": int(any(a[2] and b[2] for a, b in singles)),
                    **{
                        k: row[k]
                        for k in ("visible", "short", "first", "fallback", "vote")
                    },
                }
            )
    assert len(counts) == 390
    assert sum(shapes.values()) == 195
    assert shapes["2_readable_days"] == sum(r["points"] for r in counts) // 2
    save(
        lab / "shapes.csv",
        [{"shape": k, "questions": v} for k, v in sorted(shapes.items())],
    )
    save(lab / "ceiling.csv", counts)


if __name__ == "__main__":
    s, notes, prior, root = map(Path, sys.argv[2:])
    lab = root / "vote"
    if sys.argv[1] == "select":
        select(notes, prior, root)
    elif sys.argv[1] == "dates":
        dates(s, notes, prior, lab, METHODS, VOTE)
    elif sys.argv[1] == "score":
        score(s, notes, prior, lab, METHODS, VOTE)
        ceiling(s, notes, prior, lab)
    else:
        raise ValueError(sys.argv[1])
