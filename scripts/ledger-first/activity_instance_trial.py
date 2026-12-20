"""Rebuild the source choices and project proposals into a disposable NornicDB graph."""

import json
import re
import sys
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

from activity_instance import admit, allow, options, rank
from agreement_cypher import write_batches
from clauses import csv_rows
from client import DB
from date_links import Link
from date_links_trial import METHODS, NAME
from elapsed import representatives
from elapsed_cross import CROSS, handles
from elapsed_trial import clocks
from event_year import consensus
from event_year_trial import walk
from identity_slots_dates import verify
from measure import save, sha
from reader import load
from recursive_reports import READERS, STUDY
from report_answers import prepare
from specialist_extract import fictional

ID = "temporal-activity-instance"
FEATURES = re.compile(
    r"\b(?:black|white|red|grey|gray|silver|green|blue|yellow|orange|dark|compact|van|sedan|suv|pickup|truck|hatchback|coupe)\b",
    re.IGNORECASE,
)


def routes(notes, root, lab, checks):
    clocks(notes, root, lab, [])
    reports, _ = fictional(notes / "temporal-agreement")
    by = {
        (r["report"], r["cut"]): r
        for r in csv_rows(lab / "police.csv")
        if r["mode"] == "explicit"
    }
    out = []
    for cut in ("arrival", "final"):
        for a, b in combinations(reports, 2):
            x, y = [by[r["id"], cut] for r in (a, b)]
            relay = "relay" in (x["reason"], y["reason"])
            shared = bool(
                set(FEATURES.findall(a["text"].lower()))
                & set(FEATURES.findall(b["text"].lower()))
            )
            u, v = int(x["vehicle"]), int(y["vehicle"])
            hard = bool(u and u == v)
            conflict = bool(u and v and u != v)
            data = [False, conflict, relay, hard, False, True]
            decision = allow(*data)
            checks.append([*data, decision])
            out.append(
                {
                    "cut": cut,
                    "a": a["id"],
                    "b": b["id"],
                    "relay": int(relay),
                    "words": int(shared and not relay),
                    "vehicle": int(decision),
                    "opposed": int(conflict and not relay),
                }
            )
    assert len(out) == 380
    save(lab / "pairs.csv", out)


def graph(prior, lab, tasks):
    # Keep proposals local to the requested pair. Each endpoint names a source and a date position.
    rows = []
    for scope, (_, _, pool, _) in enumerate(tasks):
        for (l, r), f in pool.items():
            rows.append(
                dict(
                    uid=len(rows) + 1, scope=scope, a=l[0], i=l[1], b=r[0], j=r[1], **f
                )
            )
    with DB(prior / "probe", lab / "instances.log") as db:
        write_batches(
            db,
            """UNWIND $batch AS x
         CREATE (:EventMention {scope:x.scope,slot:x.a,stamp:x.i})
         -[:CANDIDATE_PAIR {uid:x.uid,state:x.state,soft:x.soft,eligible:x.eligible,
           independent:x.independent,linkscore:x.linkscore,allowed:x.allowed,anchor:x.anchor}]->
         (:EventMention {scope:x.scope,slot:x.b,stamp:x.j})""",
            rows,
        )
        got = db.run("""MATCH (a:EventMention)-[e:CANDIDATE_PAIR]->(b:EventMention)
         WHERE a.scope=b.scope AND (a.slot<>b.slot OR a.stamp<>b.stamp)
         RETURN e.uid,a.scope,a.slot,a.stamp,b.slot,b.stamp,e.state,e.soft,e.eligible,
         e.independent,e.linkscore,e.allowed,e.anchor""")
    assert sorted(got) == [list(r.values()) for r in rows]
    result = [{} for _ in tasks]
    for _, scope, a, i, b, j, *values in sorted(got):
        pair = ((a, i), (b, j))
        result[scope][pair] = dict(zip(tasks[scope][2][pair], values, strict=True))
    return result


def predict(s, notes, prior, root, worlds, lab):
    verify(notes, root, "seal.csv", NAME)
    verify(notes, worlds / "cross", "seal.csv", CROSS)
    checks = []
    routes(notes, root, lab, checks)
    assert sha(lab / "police.csv") == sha(worlds / "cross/police.csv")
    prev = defaultdict(list)
    for row in csv_rows(worlds / "cross/candidates.csv"):
        prev[row["name"], row["arm"]].append(handles(row))
    picks = {
        (r["name"], r["arm"], r["method"]): handles(r)
        for r in csv_rows(root / "picks.csv")
        if r["policy"] == "disjoint"
    }
    fields = {
        (k, t, a, b): [Link(*x) for x in xs]
        for k, t, a, b, xs in load(root / "links.json")
    }
    tasks = []
    for n, arm, bank, targets, lists, _ in prepare(s, notes, prior, STUDY, READERS):
        methods = [picks.pop((n, arm, m)) for m in METHODS]
        votes = [Counter(x) for x in zip(*methods, strict=True)]
        options_by_pair = dict(
            options(n.rsplit("-", 1)[0], bank, targets, lists, fields, votes)
        )
        old = prev.pop((n, arm), [])
        assert all(p in options_by_pair for p in old)
        dates = {
            (idx, j): tuple(bank[idx - 1]["dates"][j - 1])
            for p in options_by_pair
            for idx, j in p
        }
        tasks.append(({"name": n, "arm": arm}, dates, options_by_pair, old))
    assert not picks and not prev and len(tasks) == 400
    paths = {}
    ids = {}
    ranks = []
    answers = []
    for (meta, dates, _, old), pool in zip(
        tasks, graph(prior, lab, tasks), strict=True
    ):
        policies = rank(pool, old)
        for p, f in pool.items():
            (a, i), (b, j) = p
            for strict in (False, True):
                checks.append(
                    [
                        p[0] == p[1],
                        f["state"] == "conflict",
                        f["state"] == "uncertain",
                        f["state"] in ("shared", "distinct"),
                        bool(f["soft"]),
                        strict,
                        bool(f["anchor" if strict else "allowed"]),
                    ]
                )
            ranks.append(
                dict(
                    **meta,
                    a=a,
                    i=i,
                    b=b,
                    j=j,
                    **f,
                    **{
                        k: vs.index(p) + 1 if p in vs else 0
                        for k, vs in policies.items()
                    },
                )
            )
        for method, vs in policies.items():
            rec = dict(**meta, method=method, case=-1, eligible=0, full=0, anchor=0)
            if vs:
                p = vs[0]
                stamps = tuple(dates[h] for h in p)
                if stamps not in ids:
                    ids[stamps] = len(paths)
                    paths[ids[stamps]] = representatives(*stamps)
                rec.update(
                    case=ids[stamps],
                    eligible=pool[p]["eligible"],
                    full=int(all(v[0] for v in stamps)),
                    anchor=pool[p]["anchor"],
                )
            answers.append(rec)
    values = walk(prior, lab, paths)
    decisions = []
    for r in answers:
        full = bool(r["full"])
        eligible = r["eligible"] == 2
        gap = consensus([v for v in values.get(r["case"], []) if full or v <= 90])
        for col, strict in (("checked", False), ("backed", True)):
            args = [eligible, full, bool(r["anchor"]), gap is not None, strict]
            accept = admit(*args)
            decisions.append([*args, accept])
            r[col] = gap if accept else "U"
        r["conditional"] = gap if eligible and gap is not None else "U"
        r["backed90"] = r["conditional"] if r["anchor"] else "U"
    assert len(answers) == 2000
    save(lab / "options.csv", ranks)
    save(lab / "answers.csv", answers)
    (lab / "checks.json").write_text(json.dumps([checks, decisions]))
    save(
        lab / "seal.csv",
        [
            {"file": f, "sha256": sha(lab / f)}
            for f in (
                "options.csv",
                "answers.csv",
                "chain.csv",
                "arcs.csv",
                "dated.csv",
                "checks.json",
                "police.csv",
                "pairs.csv",
            )
        ],
    )
    print(
        len(ranks),
        "pair records",
        len(paths),
        "calendar inputs",
        len(checks),
        "link checks",
        len(decisions),
        "answer checks",
    )


if __name__ == "__main__":
    predict(*map(Path, sys.argv[1:]))
