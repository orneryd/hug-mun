"""Review accepted endpoints and collisions after scoring, without exposing excerpts."""

import sys
from pathlib import Path

from answer_gate import pool
from answer_passages import fact
from attach_score import compatible, reference
from clauses import csv_rows
from endpoint_refs import fragments
from group_compare import keyed
from measure import save, sha
from reader import load
from resolve_audit import labels
from speech_roles import project


def explain(b, base, prev, out):
    for row in csv_rows(out / "frozen.csv"):
        assert sha(out / row["file"]) == row["sha256"]
    refs = {name: (groups, reference(q)) for name, q, _, groups in labels(b) if groups}
    plans = load(base / "plans.json")
    packets = load(prev / "split/packets.json")
    inputs, claims = {}, {}
    for r in load(base / "records.json"):
        span, choices, *_ = project(r)
        inputs[r["uid"]] = r | {"window": span}
        claims[r["uid"]] = choices["agreement"]
    trace = keyed(out / "requests.csv", "name", "side", "method")
    rows = []
    for r in csv_rows(out / "decisions.csv"):
        name = r["name"]
        if r["arm"] != "prior" or r["method"] != "qualified" or name not in refs:
            continue
        packet = packets[name]
        groups, targets = refs[name]
        for j, s in enumerate("AB"):
            stage = r["stage" + s]
            if stage not in ("full", "partial", "ambiguous"):
                continue
            role = int(r["role" + s])
            scope = name.rsplit("-", 1)[0]
            ref = fragments(packet["question"])[j]
            facts = [
                fact(inputs[u], scope, 1, ref, packet, claims, requested=role)
                for u in plans[name]["ids"][j]
            ]
            options = pool({"scope": 1, "role": role, "facts": facts})
            assert len(options) == int(r["eligible" + s])
            assert (len(options) == 1) == bool(int(r["id" + s]))
            days = {}
            for opt in options:
                x = inputs[opt["id"]]
                stamp = tuple(x[k] for k in ("year", "month", "day"))
                days.setdefault(stamp, len(days) + 1)
                rows.append(
                    {
                        "name": name,
                        "side": s,
                        "ask": trace[name, s, "qualified"]["ask"],
                        "stage": stage,
                        "role": role,
                        "uid": opt["id"],
                        "selected": int(str(opt["id"]) == r["lead" + s]),
                        "calendar_group": days[stamp],
                        "has_year": int(bool(stamp[0])),
                        "source_match": int(x["turn"] in groups[j]),
                        "day_match": int(compatible(list(stamp), targets[j])),
                    }
                )
    save(out / "diagnostic.csv", rows)


if __name__ == "__main__":
    explain(*map(Path, sys.argv[1:]))
