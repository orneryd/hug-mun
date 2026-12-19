"""Offline comparison. No reference answers, source mappings or route keys."""

import sys
from pathlib import Path

from answer_gate import pool, verify
from answer_trial import stage
from clauses import csv_rows
from event_dispatch import apply
from event_evidence import identity, resolve, specific
from event_graph import graph
from measure import save, sha
from neighbor_trial import proof
from query_intent_trial import predict as replay
from query_planning import planning
from reader import load

MODES = {"group": (True, False), "words": (False, True), "both": (True, True)}


def reduce_pool(q, xs, group, focus, cases):
    case = {"xs": xs, "group": group, "focus": focus, "lead": q["lead"]}
    cases.append(case)
    ok, *remaining = resolve(**case)
    # Preserve the nominated evidence ID as the representative of a unanimous group.
    # Leave genuinely disputed groups in the pool so the original gate abstains.
    selected = {q["lead"]} if ok else set(remaining)
    updated = q | {
        "facts": [
            f | {"matched": f["matched"] and f["id"] in selected} for f in q["facts"]
        ]
    }
    accepted = stage(updated) in ("full", "partial")
    assert accepted == bool(ok)
    return updated, remaining


def run(base, sn, prev, gn, qi, lab, *, match=specific, identify=identity):
    out = lab / "output"
    scratch = lab / "control"
    (scratch / "output").mkdir(parents=True)
    (scratch / "ledgerprobe").symlink_to(base / "ledgerprobe")
    spans, events = graph(lab, load(base / "records.json"), identify=identify)
    queries = {}

    def observe(name, side, ref, sid, kind, facts):
        q = {"scope": sid, "role": kind, "facts": facts}
        xs = []
        for fact in pool(q):
            uid = fact["id"]
            claim = events[uid]
            assert claim["role"] == kind or (kind == 1 and claim["role"] == 2)
            assert bool(fact["value"]) == (claim["stamp"] >= 10000)
            xs.append(claim | {"fits": match(ref, spans[uid])})
        queries[name, "AB"[side]] = (q, xs)

    replay(base, sn, prev, gn, scratch, parser=planning, observe=observe)
    control = scratch / "output"
    assert len(queries) == 400
    assert (control / "frozen.csv").read_bytes() == (
        qi / "exploratory/frozen.csv"
    ).read_bytes()
    rows = [
        r for r in csv_rows(control / "decisions.csv") if r["method"] == "qualified"
    ]
    assert len(rows) == 600
    cases = []
    details = []
    trials = []
    decisions = []
    for method, (group, focus) in MODES.items():
        for r in rows:
            result = r | {"method": method}
            pair = {}
            for side, which in zip("AB", ("left", "right"), strict=True):
                q, xs = queries[r["name"], side]
                q = q | {"lead": int(r["lead" + side])}
                assert stage(q) == r["stage" + side]
                updated, kept = reduce_pool(q, xs, group, focus, cases)
                pair[which] = updated
                result["eligible" + side] = len(pool(updated))
                result["stage" + side] = stage(updated)
                if len(xs) > 1:
                    details.append(
                        {
                            "name": r["name"],
                            "arm": r["arm"],
                            "method": method,
                            "side": side,
                            "offered": " ".join(str(x["uid"]) for x in xs),
                            "specific": " ".join(
                                str(x["uid"]) for x in xs if x["fits"]
                            ),
                            "retained": " ".join(map(str, kept)),
                            "events": len({x["event"] for x in xs if x["uid"] in kept}),
                            "dates": len({x["stamp"] for x in xs if x["uid"] in kept}),
                            "stage": stage(updated),
                        }
                    )
            decisions.append(result)
            trials.append(pair)
    for r, (a, b, v) in zip(decisions, verify(trials), strict=True):
        assert bool(a) == (r["stageA"] in ("full", "partial"))
        assert bool(b) == (r["stageB"] in ("full", "partial"))
        different = a and b and events[a]["event"] != events[b]["event"]
        r.update(idA=a, idB=b, elapsed=v - 1 if v and different else "")
    apply(gn, base, control, out, cases)
    assert proof("EventEvidence", cases) == [resolve(**c) for c in cases]
    save(out / "decisions.csv", decisions)
    save(out / "collisions.csv", details)
    save(
        out / "frozen.csv",
        [
            {"file": f, "sha256": sha(out / f)}
            for f in (
                "decisions.csv",
                "collisions.csv",
                "links.csv",
                "routes.csv",
                "origins.csv",
            )
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
