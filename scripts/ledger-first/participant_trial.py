"""Offline per-endpoint comparison, with no scoring fields."""

import re
import sys
from itertools import combinations
from pathlib import Path

from answer_gate import pool, verify
from answer_trial import stage
from clauses import csv_rows
from event_dispatch import apply
from event_evidence import resolve
from event_graph import graph
from event_qualifiers import qualified
from event_spelling import folded
from event_trial import reduce_pool
from measure import save, sha
from neighbor_trial import proof
from participant_graph import Participants
from participant_roles import (
    Relation,
    Role,
    pair,
    relation,
    report_roles,
    request,
    supports,
)
from participant_roles import verify as verify_roles
from query_intent_trial import predict as replay
from query_planning import planning
from reader import load
from specialist_extract import fictional


def allows(edges, want, actual, checks):
    if not want:
        return True
    who, wanted = want
    tests = [
        {
            "actor": actor,
            "role": k,
            "mode": mode,
            "wanted": wanted,
            "who": who,
            "actual": actual,
        }
        for actor, k, mode in edges or [(0, 0, 0)]
    ]
    checks.extend(tests)
    return any(map(supports, tests))


def disputed(items, ref):
    """Only an explicit current-schedule request can discard a superseded claim."""
    blocked = set()
    changed = set()
    for left, right in combinations(sorted(items, key=lambda x: x["turn"]), 2):
        kind = relation(pair(left, right))
        if kind == Relation.CONFLICT:
            blocked.update([left["uid"], right["uid"]])
        elif kind == Relation.RESCHEDULED:
            if re.search(
                r"\b(?:current|currently|updated|latest|now)\b", ref, re.IGNORECASE
            ):
                changed.add(left["uid"])
            else:
                blocked.update([left["uid"], right["uid"]])
    return blocked | changed


def police(gn, out, checks):
    reports, _ = fictional(gn)
    origins = {(r["report"], r["arm"]): r for r in csv_rows(out / "origins.csv")}
    details = []
    for r in csv_rows(out / "routes.csv"):
        item = next(v for v in reports if v["id"] == r["report"])
        relay = origins[r["report"], r["arm"]]["separate"] == "0"
        edges = report_roles(item["text"], 1, relay)
        seen = allows(edges, (1, Role.WITNESS), True, checks)
        assert not (seen and relay)
        details.append(
            {
                "report": r["report"],
                "arm": r["arm"],
                "relay": int(relay),
                "witness": int(seen),
                "role": "relay" if relay else "witness" if seen else "reporter_only",
                "vehicle": r["answer"],
                "witness_vehicle": r["answer"] if seen else "",
            }
        )
    save(out / "sightings.csv", details)


def run(base, sn, prev, gn, qi, old, lab, *, parse=request, observe_pool=None):
    out = lab / "output"
    scratch = lab / "control"
    (scratch / "output").mkdir(parents=True)
    (scratch / "ledgerprobe").symlink_to(base / "ledgerprobe")
    records = load(base / "records.json")
    people = Participants(records, out)
    spans, events = graph(lab, records, identify=qualified, enrich=people.enrich)
    queries = {}
    requests = []

    def observe(name, side, ref, sid, kind, facts):
        q = {"scope": sid, "role": kind, "facts": facts}
        want = parse(ref)
        actor = people.names.get((name.rsplit("-", 1)[0], want[0]), 0) if want else 0
        rows = []
        allowed = set()
        for f in pool(q):
            uid = f["id"]
            claim = events[uid]
            rows.append(claim | {"fits": folded(ref, spans[uid])})
            if allows(
                people.roles[uid],
                (actor, want[1]) if want else None,
                kind in (1, 2, 3),
                people.checks,
            ):
                allowed.add(uid)
        blocked = disputed([people.claims[x["uid"]] for x in rows], ref)
        queries[name, "AB"[side]] = (q, rows, allowed, blocked)
        requests.append(
            {
                "name": name,
                "side": "AB"[side],
                "role": Role(want[1]).name.lower() if want else "",
                "candidates": len(rows),
                "supported": len(allowed),
                "history_blocked": len(blocked),
            }
        )

    replay(base, sn, prev, gn, scratch, parser=planning, observe=observe)
    control = scratch / "output"
    assert (control / "frozen.csv").read_bytes() == (
        qi / "exploratory/frozen.csv"
    ).read_bytes()
    assert len(queries) == 400
    choices = [
        r for r in csv_rows(control / "decisions.csv") if r["method"] == "qualified"
    ]
    cases = []
    decisions = []
    trials = []
    for method in ("baseline", "participants", "history", "combined"):
        for r in choices:
            result = r | {"method": method}
            trial = {}
            for s, k in zip("AB", ("left", "right"), strict=True):
                q, rows, allowed, blocked = queries[r["name"], s]
                xs = [
                    x
                    for x in rows
                    if (
                        method not in ("participants", "combined")
                        or x["uid"] in allowed
                    )
                    and (
                        method not in ("history", "combined") or x["uid"] not in blocked
                    )
                ]
                current = q | {"lead": int(r["lead" + s])}
                if observe_pool is not None and method == "combined":
                    observe_pool(r["name"], r["arm"], s, current, xs)
                updated, _ = reduce_pool(current, xs, True, True, cases)
                trial[k] = updated
                result["eligible" + s] = len(pool(updated))
                result["stage" + s] = stage(updated)
            trials.append(trial)
            decisions.append(result)
    for r, (a, b, v) in zip(decisions, verify(trials), strict=True):
        distinct = a and b and events[a]["event"] != events[b]["event"]
        r.update(idA=a, idB=b, elapsed=v - 1 if v and distinct else "")
    apply(gn, base, control, out, cases)
    police(gn, out, people.checks)
    assert proof("EventEvidence", cases) == [resolve(**c) for c in cases]
    verify_roles(people.checks, people.pairs)
    save(out / "requests.csv", requests)
    save(out / "decisions.csv", decisions)
    baseline = [r for r in csv_rows(out / "decisions.csv") if r["method"] == "baseline"]
    previous = [
        r | {"method": "baseline"}
        for r in csv_rows(old / "folded/decisions.csv")
        if r["method"] == "both"
    ]
    assert baseline == previous and len(baseline) == 600
    for f in ("links.csv", "origins.csv", "routes.csv"):
        assert sha(out / f) == sha(old / "results" / f)
    save(
        out / "frozen.csv",
        [
            {"file": f, "sha256": sha(out / f)}
            for f in (
                "links.csv",
                "origins.csv",
                "routes.csv",
                "sightings.csv",
                "participants.csv",
                "claims.csv",
                "relations.csv",
                "requests.csv",
                "decisions.csv",
            )
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
