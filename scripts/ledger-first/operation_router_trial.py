"""Execute typed proposals over the frozen temporal readers and fictional reports."""

import json
import sys
from functools import lru_cache
from itertools import combinations, product
from pathlib import Path

from activity_instance_trial import ID
from agreement_cypher import write_batches
from clauses import csv_rows
from client import DB
from date_links import Link
from date_links_trial import NAME as LINK_STUDY
from elapsed import permitted, representatives
from elapsed_cross import handles
from elapsed_trial import clocks
from event_year import consensus, inspect
from event_year_trial import walk
from identity_slots_dates import verify
from measure import save, sha
from operation_router import accept, choose, difference, measure, route
from reader import load
from recursive_reports import READERS, STUDY
from report_answers import prepare
from window_pack import questions
from witness_gate import role

cached = lru_cache(maxsize=100000)(measure)


def store(prior, lab):
    # A quantity belongs to its original assertion, never to a clipped text.
    vertices = []
    sources = {}
    views = {}
    for r in csv_rows(prior / "views.csv"):
        scope = r["scope"]
        file = scope + ".json"
        _, graph = load(prior / "graph" / file)
        views[scope] = load(prior / "view" / file)
        for t, spans in graph.items():
            for idx, (lo, hi, body, _, risk, _) in enumerate(spans):
                if not (result := cached(body)):
                    continue
                code, value, a, b = result
                uid = len(vertices) + 1
                assert 0 <= a < b <= hi - lo
                vertices.append(
                    {
                        "uid": uid,
                        "scope": scope,
                        "turn": int(t),
                        "slot": idx,
                        "lo": lo + a,
                        "hi": lo + b,
                        "kind": code,
                        "value": value,
                        "risk": int(risk),
                    }
                )
                sources[uid] = body
    readings = {}
    with DB(prior / "probe", lab / "values.log") as db:
        write_batches(
            db,
            """UNWIND $batch AS x
        CREATE (:SourceAssertion {uid:x.uid,scope:x.scope,turn:x.turn,slot:x.slot})
        -[:MEASURES {lo:x.lo,hi:x.hi,kind:x.kind,risk:x.risk}]->
        (:Quantity {amount:x.value,unit:'days'})""",
            vertices,
        )
        rows = db.run("""MATCH (a:SourceAssertion)-[m:MEASURES]->(v:Quantity)
        WHERE v.unit='days' AND m.lo<m.hi
        RETURN a.uid,a.scope,a.turn,a.slot,m.lo,m.hi,m.kind,v.amount,m.risk""")
        assert sorted(rows) == [list(v.values()) for v in vertices]
        for uid, scope, turn, idx, lo, hi, kind, value, risk in rows:
            readings[scope, "u" + str(turn), idx] = {
                "text": sources[uid],
                "uid": uid,
                "kind": kind,
                "value": value,
                "risk": bool(risk),
            }
    assert len(readings) == len(vertices)
    print(len(readings), "linked quantities", flush=True)
    return readings, views


def compare(a, b):
    if "U" in (a, b):
        return "U"
    return int(int(a) > int(b)) - int(int(a) < int(b))


def reports(notes, root, prior, lab, checks):
    clocks(notes, root, lab, [])
    clocks_by = {
        (x["report"], x["cut"], x["mode"]): x for x in csv_rows(lab / "police.csv")
    }
    items = csv_rows(notes / "temporal-agreement/reports.csv")
    out = []
    arcs = []
    for cut, mode in product(("arrival", "final"), ("explicit", "m720")):
        for x, y in combinations(items, 2):
            a, b = [clocks_by[r["id"], cut, mode] for r in (x, y)]
            relay = "relay" in (a["reason"], b["reason"])
            record = {
                "cut": cut,
                "mode": mode,
                "a": x["id"],
                "b": y["id"],
                "relay": int(relay),
            }
            for k, q in (
                ("receipt", "Which was reported first?"),
                ("observed", "Which was observed first?"),
            ):
                op = route(q)
                assert op == k
                left, right = (
                    (x["received"], y["received"])
                    if op == "receipt"
                    else (a["minute"], b["minute"])
                )
                ans = "U" if relay else compare(left, right)
                if ans != "U":
                    arcs.append(
                        {
                            "uid": len(out) + 1,
                            "axis": k,
                            "a": int(left),
                            "b": int(right),
                        }
                    )
                record[k] = ans
                checks.append([relay, left != "U" and right != "U", ans != "U"])
            out.append(record)
    assert len(out) == 760
    with DB(prior / "probe", lab / "clocks.log") as db:
        write_batches(
            db,
            """UNWIND $batch AS x
        CREATE (:Instant {minute:x.a})-[:LEFT_TIME]->(:ReportPair {uid:x.uid,axis:x.axis})-[:RIGHT_TIME]->(:Instant {minute:x.b})""",
            arcs,
        )
        result = db.run("""MATCH (x:Instant)-[:LEFT_TIME]->(p:ReportPair)-[:RIGHT_TIME]->(y:Instant)
                         RETURN p.uid,p.axis,x.minute-y.minute""")
        assert sorted(result) == sorted(
            [[r["uid"], r["axis"], r["a"] - r["b"]] for r in arcs]
        )
        for uid, axis, delta in result:
            assert out[uid - 1][axis] == compare(delta, 0)
            out[uid - 1][axis] = compare(delta, 0)
    save(lab / "pairs.csv", out)


def run(s, notes, prior, root, inst, lab):
    verify(notes, inst, "late-seal.csv", ID)
    verify(notes, inst, "seal.csv", ID)
    verify(notes, root, "seal.csv", LINK_STUDY)
    checks = []
    reports(notes, root, prior, lab, checks)
    assert sha(lab / "police.csv") == sha(inst / "police.csv")
    fields = {
        (k, t, a, b): [Link(*x) for x in xs]
        for k, t, a, b, xs in load(root / "links.json")
    }
    previous = {
        (r["name"], r["arm"]): r
        for r in csv_rows(inst / "answers.csv")
        if r["method"] == "prior"
    }
    choices = {
        (r["name"], r["arm"], int(r["rank"])): handles(r)
        for r in csv_rows(inst / "late.csv")
        if r["mode"] == "late"
    }
    readings, views = store(prior, lab)
    query = questions(s, notes)
    paths = {}
    ids = {}
    rows = []
    flags = []
    for name, arm, bank, targets, _, _ in prepare(s, notes, prior, STUDY, READERS):
        scope, num = name.rsplit("-", 1)
        selected = views[scope][int(num) - 3][arm][2]
        values = [
            readings[scope, k, i]
            for k, indices in selected.items()
            for i in indices
            if (scope, k, i) in readings
        ]
        q = query[name][0]
        op = route(q)
        item, gate = choose(op, q, values)
        flags.append([*gate, accept(*gate)])
        before = previous.pop((name, arm))
        base = before["checked"]
        direct = item["value"] if item else "U"
        diff = difference(q) if op == "difference" else None
        routed = base
        if op not in ("gap", "duration", "deviation"):
            routed = "U"
        elif direct != "U":
            routed = direct if base == "U" or int(base) == direct else "U"
        record = {
            "name": name,
            "arm": arm,
            "route": op,
            "values": len(values),
            "source": item["uid"] if item else 0,
            "question_change": abs(diff[0] - diff[1]) if diff else "U",
            "unit": diff[2] if diff else "U",
            "previous": base,
            "direct": direct,
            "routed": routed,
        }
        for rank in (1, 2):
            pair = choices.pop((name, arm, rank))
            stamps = []
            ok = True
            if all(pair):
                for (a, j), t in zip(pair, targets, strict=True):
                    x = bank[a - 1]
                    stamps.append(tuple(x["dates"][j - 1]))
                    if len(x["dates"]) == 1:
                        ok &= inspect(bank, a - 1, t)[0] in (
                            "accepted",
                            "partial",
                            "anchored",
                        )
                    else:
                        f = fields[scope, x["turn"], x["start"], x["end"]][j - 1]
                        ok &= bool(t and f.kind == role(t) and not f.risk)
            key = tuple(stamps)
            if key not in ids:
                ids[key] = len(paths)
                paths[ids[key]] = representatives(*key) if key else ()
            record[f"case{rank}"] = ids[key]
            record[f"ok{rank}"] = int(bool(key) and ok)
        rows.append(record)
    assert len(rows) == 400 and not choices and not previous
    graph = walk(prior, lab, paths)
    keys = list(ids)
    for r in rows:
        usable = r["route"] in ("gap", "duration", "deviation")
        for mode in ("explicit", "d90", "same"):
            answers = []
            for i in (1, 2):
                k = r[f"case{i}"]
                value = (
                    consensus(permitted(*keys[k], paths[k], graph[k], "", None, mode))
                    if keys[k] and usable
                    else None
                )
                answers.append(value if value is not None else "U")
            r[mode] = answers[0]
            r[mode + "_eligible"] = answers[0] if r["ok1"] else "U"
            r[mode + "_agree"] = answers[0] if answers[0] == answers[1] else "U"
    save(lab / "answers.csv", rows)
    (lab / "checks.json").write_text(json.dumps([flags, checks]))
    save(
        lab / "seal.csv",
        [
            {"file": f, "sha256": sha(lab / f)}
            for f in (
                "answers.csv",
                "checks.json",
                "chain.csv",
                "arcs.csv",
                "dated.csv",
                "windows.csv",
                "routes.csv",
                "police.csv",
                "pairs.csv",
            )
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
