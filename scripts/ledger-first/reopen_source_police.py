"""Reopen reports, then bound a missing time under explicit scenario assumptions."""

import json
import re
import sys
from collections import defaultdict
from datetime import datetime
from itertools import combinations
from pathlib import Path

from agreement_cypher import write_batches
from clauses import csv_rows
from client import DB
from elapsed import elapsed_clock
from elapsed_trial import clocks
from measure import save, sha
from operation_router_more import order
from reopen_source_graph import resolve
from specialist_extract import fictional


def envelope(text, receipt, cut, spec, travel):
    if not re.search(r"\bearlier tonight\b", text, re.IGNORECASE):
        return None
    sites = {
        v
        for k, v in spec["places"].items()
        if re.search(r"\b" + re.escape(k) + r"\b", text, re.IGNORECASE)
    }
    if len(sites) != 1:
        return None
    site = sites.pop()
    if travel is None:
        return (0, receipt)
    tracks = defaultdict(list)
    for entity, _, loc, t, received in spec["anchors"]:
        if cut == "final" or received <= receipt:
            tracks[entity].append((loc, t))
    feasible = [
        u
        for u in range(receipt + 1)
        if any(
            all(abs(t - u) >= travel[site, loc] for loc, t in group)
            for group in tracks.values()
        )
    ]
    if feasible:
        return feasible[0], feasible[-1]
    return None


def bounds(item, text, origin, receipt, cut, mode, spec, roads):
    if item["minute"] != "U":
        t = int(item["minute"])
        return t, t
    if item["reason"] == "qualified":
        clean, count = re.subn(
            r"\b(?:around|approximately|about)\s+(?=\d{1,2}:\d\d\b)",
            "",
            text,
            flags=re.IGNORECASE,
        )
        why, opts = elapsed_clock(clean, origin, receipt, 720)
        if count == 1 and why == "selected" and len(opts) == 1:
            t = receipt - opts[0]
            return max(receipt - 719, t - 2), min(receipt, t + 2)
    if item["reason"] == "unknown" and mode in ("incident", "travel"):
        return envelope(text, receipt, cut, spec, roads if mode == "travel" else None)
    return None


def run(notes, prior, links, router, lab):
    from agreement_routes import shortest

    reports, spec = fictional(notes / "temporal-agreement")
    roads = shortest(spec["minimum_minutes_undirected"])
    ref = datetime.fromisoformat(spec["reference"])
    origin = ref.hour * 60 + ref.minute
    bank = {
        "u" + str(i): [[0, len(r["text"]), r["text"]]] for i, r in enumerate(reports, 1)
    }
    ptr = [(k, 0, 0, min(16, v[0][1])) for k, v in bank.items()]
    sub = lab / "fiction"
    sub.mkdir()
    (recovered,) = resolve(prior, sub, [(bank, ptr)])
    assert [recovered[p] for p in ptr] == [r["text"] for r in reports]
    clocks(notes, links, lab, [])
    assert sha(lab / "police.csv") == sha(router / "police.csv")
    timers = {
        (r["report"], r["cut"], r["mode"]): r for r in csv_rows(lab / "police.csv")
    }
    base = {
        (r["cut"], r["a"], r["b"]): r["answer"]
        for r in csv_rows(router / "intervals.csv")
        if r["epsilon"] == "2"
    }
    rows = []
    ranges = []
    inputs = []
    checks = []
    for cut in ("arrival", "final"):
        for mode in ("explicit", "radius", "incident", "travel"):
            times = {}
            for r, p in zip(reports, ptr, strict=True):
                item = timers[
                    r["id"], cut, "explicit" if mode == "explicit" else "m720"
                ]
                val = (
                    bounds(
                        item,
                        recovered[p],
                        origin,
                        int(r["received"]),
                        cut,
                        mode,
                        spec,
                        roads,
                    )
                    if mode != "explicit" or item["minute"] != "U"
                    else None
                )
                times[r["id"]] = val
                ranges.append(
                    {
                        "cut": cut,
                        "mode": mode,
                        "report": r["id"],
                        "lo": val[0] if val else "U",
                        "hi": val[1] if val else "U",
                    }
                )
            for a, b in combinations(times, 2):
                left, right = times[a], times[b]
                value = order(left, right)
                if mode == "radius":
                    assert str(value) == base.pop((cut, a, b))
                rows.append({"a": a, "b": b, "cut": cut, "mode": mode, "answer": value})
                if left and right:
                    inputs.append(
                        {
                            "uid": len(rows),
                            "a": left[0],
                            "b": left[1],
                            "c": right[0],
                            "d": right[1],
                        }
                    )
                    checks.append([*left, *right, 2 if value == "U" else value])
    assert not base
    with DB(prior / "probe", lab / "ranges.log") as db:
        write_batches(
            db,
            """UNWIND $batch AS z CREATE
        (:ClockRange {lo:z.a,hi:z.b})-[:COMPARE {uid:z.uid}]->(:ClockRange {lo:z.c,hi:z.d})""",
            inputs,
        )
        got = db.run("""MATCH (a:ClockRange)-[r:COMPARE]->(b:ClockRange)
        RETURN r.uid,CASE WHEN a.hi<b.lo THEN -1 WHEN b.hi<a.lo THEN 1
        WHEN a.lo=a.hi AND b.lo=b.hi AND a.lo=b.lo THEN 0 ELSE 2 END""")
        assert sorted(got) == [
            [x["uid"], y[-1]] for x, y in zip(inputs, checks, strict=True)
        ]
        for uid, v in got:
            rows[uid - 1]["answer"] = v if v != 2 else "U"
    save(lab / "ranges.csv", ranges)
    save(lab / "relation.csv", rows)
    (lab / "bounds.json").write_text(json.dumps(checks))
    save(
        lab / "seal.csv",
        [
            {"file": f, "sha256": sha(lab / f)}
            for f in (
                "counts.csv",
                "packets.json",
                "addresses.json",
                "police.csv",
                "ranges.csv",
                "relation.csv",
                "bounds.json",
                "fiction/addresses.json",
            )
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
