"""Project source-local date relationships in a temporary database per conversation."""

import json
import sys
from collections import Counter
from pathlib import Path

from agreement_cypher import write_batches
from claim_scope import classify
from clauses import csv_rows
from client import DB
from measure import save, sha
from reader import digest, load


def project(probe, folder, scope, items):
    claims = []
    links = []
    for (turn, lo, hi), fields in items.items():
        uid = len(claims) + 1
        claims.append({"uid": uid, "source": turn, "lo": lo, "hi": hi})
        for ordinal, (a, b, kind, flag) in enumerate(fields):
            assert 0 <= a < b <= hi - lo
            links.append(
                {
                    "uid": uid,
                    "n": ordinal,
                    "a": lo + a,
                    "b": lo + b,
                    "kind": kind,
                    "caution": flag,
                }
            )
    if not claims:
        return {}
    with DB(probe, folder / (scope + ".log")) as db:
        db.run("CREATE CONSTRAINT span_key FOR (s:Assertion) REQUIRE s.uid IS NODE KEY")
        write_batches(
            db,
            "UNWIND $batch AS x CREATE (:Assertion {uid:x.uid,source:x.source,lo:x.lo,hi:x.hi})",
            claims,
        )
        write_batches(
            db,
            """UNWIND $batch AS x MATCH (s:Assertion {uid:x.uid})
        WHERE s.lo<=x.a AND x.b<=s.hi
        CREATE (s)-[:HAS_DATE {kind:x.kind,caution:x.caution}]->(:DateMention {idx:x.n,lo:x.a,hi:x.b})""",
            links,
        )
        rows = db.run("""MATCH (s:Assertion)-[r:HAS_DATE]->(d:DateMention)
        RETURN s.uid,d.idx,d.lo,d.hi,r.kind,r.caution""")
    assert sorted(rows) == [list(r.values()) for r in links]
    got = {k: [] for k in items}
    keys = list(items)
    for uid, n, a, b, k, risk in sorted(rows):
        key = keys[uid - 1]
        assert len(got[key]) == n
        got[key].append((a - key[1], b - key[1], k, risk))
    assert got == items
    return got


def ingest(s, notes, prior, lab):
    folder = lab / "roles"
    folder.mkdir()
    inventory = {
        x["scope"]: x["inputs"]
        for x in csv_rows(notes / "temporal-attention-window/results/inventory.csv")
    }
    results = []
    for item in csv_rows(notes / "temporal-event-spans/graphs.csv"):
        scope = item["scope"]
        if scope == "fiction":
            continue
        source = s / "ledger-first-2026-12-17/inputs" / (scope + ".json")
        path = prior / "graph" / (scope + ".json")
        assert sha(source) == inventory.pop(scope) and sha(path) == item["sha"]
        docs = dict(load(source))
        key, graph = load(path)
        assert key == digest(list(docs.items()))
        items = {}
        for turn, spans in graph.items():
            text = docs[int(turn)]
            for lo, hi, body, _, blocked, dates in spans:
                if dates:
                    assert text[lo:hi] == body
                    items[int(turn), lo, hi] = classify(body, dates, blocked, text[:lo])
        actual = project(prior / "probe", folder, scope, items)
        dest = folder / (scope + ".json")
        dest.write_text(json.dumps([[*k, v] for k, v in actual.items()]))
        c = Counter(kind for fields in actual.values() for _, _, kind, _ in fields)
        results.append(
            {
                "scope": scope,
                "dated": len(items),
                "unparsed": sum(not v for v in actual.values()),
                "mentions": sum(c.values()),
                "flagged": sum(r for v in actual.values() for _, _, _, r in v),
                **{k: c[k] for k in "OSDB"},
                "hash": sha(dest),
            }
        )
        if len(results) % 10 == 0:
            print("graphs", len(results), flush=True)
    assert len(results) == 100 and not inventory
    save(lab / "graphs.csv", results)


if __name__ == "__main__":
    ingest(*map(Path, sys.argv[1:]))
