"""Replay rankings over frozen evidence, independently of label access."""

import json
import sys
from collections import Counter
from pathlib import Path

from axes_trial import excerpt
from clauses import LIMIT, csv_rows
from client import DB
from frame_dates import lookup, normalized_date
from frame_infer import MODEL, body, questions, sources
from measure import save
from neighbor_trial import proof
from reader import digest, load
from shared_frame import Store, frame, prioritize, specific

ARMS = ("hybrid", "details", "loose", "strict", "combined")


def decode(items, path, proposals=None):
    for (scope, key, text, source), row in zip(items, csv_rows(path), strict=True):
        assert (scope, key, digest([MODEL, body(text)])) == (
            row["scope"],
            row["key"],
            row["request"],
        )
        ready, reason = frame(scope, text, row["frame"], source=source)
        if ready and proposals is not None:
            ready = normalized_date(ready, text, row["frame"], proposals)
        yield scope, key, ready, reason, source


def ingest(db, prior, ref, lab, proposals=None):
    store = Store(db)
    stats = Counter()
    quotes = {}
    batch = []
    for _, key, x, reason, source in decode(
        sources(prior, ref), lab / "statements.csv", proposals
    ):
        stats[reason] += 1
        if x:
            batch.append(x | {"uid": key, "turn": source["turn"]})
            quotes[key] = source["quote"]
            if len(batch) >= 100:
                store.put(batch)
                batch = []
    store.put(batch)
    assert sum(stats.values()) == 1330
    assert db.run("MATCH (s:FrameReading) RETURN count(s)") == [[stats["ok"]]]
    return store, stats, quotes


def choose(store, q, ranks, strict, tests, expected):
    if q is None:
        return 0, []
    hits = store.find(q, ranks, strict)
    turns = {x["turn"] for x in hits}
    picked = next(iter(turns)) if len(turns) == 1 else 0
    pool = [x for x in store.records.values() if x["scope"] == q["scope"]]
    tests.append(
        {"request": q | {"turn": 0}, "pool": pool, "ranks": ranks, "strict": strict}
    )
    expected.append([picked or None, prioritize(ranks, picked)])
    return picked, hits


def panel(prior, ref, prev, sub, lab, notes=None):
    proposals = lookup(prior, ref, prev, notes, lab) if notes else None
    prefix = "date-" if notes else ""
    with DB(lab / "ledgerprobe", lab / (prefix + "study.log")) as db:
        store, stats, quotes = ingest(db, prior, ref, lab, proposals)
        query = {}
        reasons = Counter()
        for scope, key, x, why, _ in decode(
            questions(prev, ref), lab / "queries.csv", proposals
        ):
            query[key] = (x, why)
            reasons[why] += 1
        assert len(query) == 332
        print("ingest", stats, "queries", reasons)
        print(
            "canonical source/query",
            sum("month=" in str(x["dates"]) for x in store.records.values()),
            sum("month=" in str(x["dates"]) for x, w in query.values() if x),
        )
        print("stored dates", sum(bool(x["dated"]) for x in store.records.values()))
        historical = {(r["name"], r["arm"]): r for r in load(sub / "caller.json")}
        ranks = load(prev / "ranks.json")
        packets = load(prev / "split/packets.json")
        tests = []
        expected = []
        rows = []
        for name, p in sorted(packets.items()):
            assert len(p["evidence"]) <= LIMIT
            frozen = historical[name, "details"]
            assert frozen["same"] and digest(p["evidence"]) == frozen["packet"]
            sides = []
            for i, k in enumerate("AB"):
                key = name + k
                q, why = query.get(key, (None, "unparsed"))
                original = ranks[key]["rrf"] if key in query else []
                assert len(original) <= 24 and len(original) == len(set(original))
                assert original == historical[name, "hybrid"]["sides"][i]["ids"]
                prior_order = frozen["sides"][i]["ids"]
                assert set(original) == set(prior_order)
                loose, options = choose(store, q, original, False, tests, expected)
                strict, hits = choose(store, q, original, True, tests, expected)
                assert {x["uid"] for x in hits} <= {x["uid"] for x in options}
                strict_order = prioritize(original, strict)
                views = {
                    "hybrid": original,
                    "details": prior_order,
                    "loose": prioritize(original, loose),
                    "strict": strict_order,
                    "combined": strict_order if strict else prior_order,
                }
                assert all(
                    set(v) == set(original) and len(v) == len(original)
                    for v in views.values()
                )
                dates = {x["dated"] for x in hits}
                available = bool(
                    strict
                    and len(hits) == 1
                    and len(dates) == 1
                    and 0 not in dates
                    and quotes[hits[0]["uid"]] in excerpt(p["evidence"], strict)
                )
                sides.append(
                    {
                        "why": why,
                        "complete": int(bool(q and specific(q))),
                        "loose": loose,
                        "strict": strict,
                        "candidates": len(options),
                        "matches": len(hits),
                        "dated": next(iter(dates)) if available else 0,
                        "views": views,
                    }
                )
            rows.append(
                {
                    "name": name,
                    "packet": digest(p["evidence"]),
                    "reader": digest(p),
                    "chars": len(p["evidence"]),
                    "sides": sides,
                }
            )
        assert len(rows) == 200
        for i in range(0, len(tests), 50):
            assert proof("SharedFrame", tests[i : i + 50]) == expected[i : i + 50]
        print("Lean checks", len(tests))
        (lab / (prefix + "panel.json")).write_text(json.dumps(rows))
        save(
            lab / (prefix + "gate.csv"),
            [
                {"stage": label, "reason": reason, "count": val}
                for label, tally in (("ingest", stats), ("query", reasons))
                for reason, val in sorted(tally.items())
            ],
        )


if __name__ == "__main__":
    panel(*map(Path, sys.argv[1:]))
