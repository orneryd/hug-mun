"""Resolve source spans from the checked report graph through isolated Cypher."""

import json
import sys
from pathlib import Path

from agreement_cypher import write_batches
from clauses import csv_rows
from client import DB
from identity_slots_dates import verify
from measure import save, sha
from operation_router import route
from operation_router_dense import restore_compact
from operation_router_pack import NAME
from reader import load
from recursive_reports import READERS
from reopen_source import aligned, candidates, choose, packet

STUDY = "temporal-reopen-source"


def resolve(prior, lab, tasks):
    pointers = []
    for scope, (bank, chosen) in enumerate(tasks):
        for k, i, a, b in chosen:
            lo, hi, body = bank[k][i][:3]
            pointers.append(
                {
                    "uid": len(pointers) + 1,
                    "scope": scope,
                    "turn": int(k[1:]),
                    "slot": i,
                    "lo": lo,
                    "hi": hi,
                    "a": lo + a,
                    "b": lo + b,
                    "body": body,
                }
            )
    # Only a query-local projection of requested edges. The baseline built the whole chains.
    with DB(prior / "probe", lab / "open.log") as db:
        write_batches(
            db,
            """UNWIND $batch AS x
         CREATE (:SourceRequest {uid:x.uid,scope:x.scope,turn:x.turn,slot:x.slot,a:x.a,b:x.b})
         -[:LOCATES]->(:Statement {scope:x.scope,turn:x.turn,slot:x.slot,lo:x.lo,hi:x.hi,body:x.body})""",
            pointers,
        )
        got = db.run("""MATCH (p:SourceRequest)-[:LOCATES]->(s:Statement)
         WHERE p.scope=s.scope AND p.turn=s.turn AND p.slot=s.slot
          AND s.lo<=p.a AND p.a<p.b AND p.b<=s.hi
         RETURN p.uid,s.scope,s.turn,s.slot,s.lo,s.hi,p.a,p.b,s.body""")
    assert sorted(got) == [list(x.values()) for x in pointers]
    outputs = [{} for _ in tasks]
    checks = []
    for uid, scope, t, i, lo, hi, a, b, body in sorted(got):
        k = "u" + str(t)
        source = tasks[scope][0][k][i][2]
        clip = source[a - lo : b - lo]
        assert aligned(lo, hi, a, b, body, clip) and source == body
        outputs[scope][k, i, a - lo, b - lo] = body
        checks.append([lo, hi, a, b, len(body), len(clip)])
    (lab / "addresses.json").write_text(json.dumps(checks))
    return outputs


def open_packets(s, prior, lab, scopes):
    tasks = []
    for scope, bank, pools, contexts in scopes:
        for j, record in enumerate(
            load(s / "beam-m3-2026-12-17/data" / scope / "blind.json"), 1
        ):
            q = record["question"]
            if route(q) != "sequence":
                continue
            for arm in READERS:
                name = f"{scope}-{j}"
                key = f"{name}_{arm}_192_dense"
                if key not in contexts:
                    continue
                ptr = contexts[key]
                ranked = candidates(bank, ptr, q, pools[j - 1][arm])
                chosen = choose(bank, ranked)
                tasks.append((name, arm, bank, q, ptr, ranked, chosen))
    contents = resolve(prior, lab, [(x[2], x[-1]) for x in tasks])
    for (n, arm, bank, q, ptr, ranked, chosen), values in zip(
        tasks, contents, strict=True
    ):
        sets = {"clips": ptr, **packet(bank, ranked, chosen, q, values)}
        yield n, arm, q, bank, sets


def predict(s, notes, prior, router, lab):
    verify(notes, router, "seal.csv", NAME)
    verify(notes, router, "dense-seal.csv", NAME)

    def scopes():
        for r in csv_rows(prior / "views.csv"):
            scope = r["scope"]
            filename = scope + ".json"
            assert sha(prior / "pool" / filename) == r["pool"]
            bank = {"u" + k: v for k, v in load(prior / "graph" / filename)[1].items()}
            yield (
                scope,
                bank,
                load(prior / "pool" / filename),
                load(router / "dense" / filename),
            )

    rows = []
    selected = {}
    for n, arm, _, bank, sets in open_packets(s, prior, lab, scopes()):
        for method, ptr in sets.items():
            width, text = restore_compact(bank, ptr)
            full = sum(
                a == 0 and b == len(bank[k][i][2])
                for k, parts in ptr.items()
                for i, a, b in parts
            )
            selected[n + "_" + arm + "_" + method] = ptr
            rows.append(
                {
                    "name": n,
                    "arm": arm,
                    "method": method,
                    "chars": width,
                    "turns": len(text),
                    "statements": sum(map(len, ptr.values())),
                    "full": full,
                }
            )
    assert len(rows) == 2340
    save(lab / "counts.csv", rows)
    (lab / "packets.json").write_text(json.dumps(selected, separators=(",", ":")))
    print(len(rows), "packets", flush=True)


if __name__ == "__main__":
    predict(*map(Path, sys.argv[1:]))
