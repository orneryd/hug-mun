"""Diagnostic only. Never change the prior predictions or consult scoring labels."""

import sys
from pathlib import Path

from answer_passages import fact
from endpoint_refs import fragments
from measure import save
from participant_roles import revision
from query_intent import label
from query_planning import planning
from reader import load
from speech_roles import project


def trace(base, prev, out):
    packets = load(prev / "split/packets.json")
    plans = load(base / "plans.json")
    leads = load(base / "selected.json")
    rows = []
    for r in load(base / "records.json"):
        uid = r["uid"]
        span, methods, *_ = project(r)
        if not revision(span):
            continue
        tally = {
            "uid": uid,
            "year": int(bool(r["year"])),
            "accepted": int(bool(methods["agreement"])),
            "offered": 0,
            "prior_lead": 0,
            "asked_plan": 0,
            "grounded_match": 0,
            "matched_lead": 0,
        }
        for row in leads:
            name = row["name"]
            packet = packets[name]
            refs = fragments(packet["question"]) or ("", "")
            for j, ids in enumerate(plans[name]["ids"]):
                if uid not in ids:
                    continue
                selected = row["prior"][j]["uid"] == uid
                tally["offered"] += 1
                tally["prior_lead"] += selected
                req = label(planning(refs[j]), True)
                if req != 4:
                    continue
                tally["asked_plan"] += 1
                x = fact(
                    r | {"window": span},
                    name.rsplit("-", 1)[0],
                    1,
                    refs[j],
                    packet,
                    {uid: {4}},
                    requested=req,
                )
                if x["scope"] and x["grounded"] and x["matched"]:
                    tally["grounded_match"] += 1
                    tally["matched_lead"] += selected
        rows.append(tally)
    save(out / "trace.csv", rows)


if __name__ == "__main__":
    trace(*map(Path, sys.argv[1:]))
