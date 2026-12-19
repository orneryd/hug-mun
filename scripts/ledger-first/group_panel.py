"""Apply a joint assignment policy while keeping every source passage available."""

import sys
from collections import Counter
from pathlib import Path

from clauses import csv_rows
from group_dates import groups
from hint_luna import infer
from hint_panel import prepare_records, read_codes
from leads_luna import identity
from measure import save, sha
from neighbor_trial import proof
from reader import load
from role_clauses import run as diagnostic
from role_extract import task
from role_panel import ground
from role_rules import OBSERVED, decode, project


def binding(pos, base, slot):
    x = slot["source"]

    def absolute(key):
        return base + x[key] if x[key] else 0

    return {
        "date": pos,
        "event": absolute("event"),
        "action": absolute("action"),
        "cue": absolute("cue"),
        "link": absolute("link"),
        "kind": x["status"],
    }


def contested(x, pool):
    return x["kind"] in OBSERVED and any(
        y["kind"] in OBSERVED
        and y["date"] != x["date"]
        and all(y[k] == x[k] for k in ("event", "action", "cue", "link"))
        for y in pool
    )


def readings(args, lab):
    fields = csv_rows(lab / "fields.csv")
    outputs = {}
    tests = []
    decisions = []
    counts = Counter()
    for group in groups(*args):
        checks = []
        for pos, row in group:
            i = len(outputs) + 1
            words = row[3]
            req = task(words)
            assert identity(req) == fields[i - 1]["request"]
            slots = project(words, decode(req, fields[i - 1]["code"]))
            outputs[i] = slots
            for slot in slots:
                x = binding(pos, pos - words.index("TARGET") - 1, slot)
                checks.append((slot, x))
        pool = [x for _, x in checks]
        for slot, x in checks:
            conflict = contested(x, pool)
            tests.append({"x": x, "pool": pool, "evidence": slot["facts"].copy()})
            if conflict:
                counts["shared"] += 1
                counts["blocked"] += int(slot["accepted"] != 0)
                slot["facts"]["veto"] = True
                slot["accepted"] = 0
                slot["validated"] = ""
            decisions.append(slot["accepted"])
    assert len(outputs) == len(fields)
    assert proof("JointTime", tests) == decisions
    save(
        lab / "output" / "ownership.csv",
        [
            {
                "slots": len(tests),
                "shared": counts["shared"],
                "blocked": counts["blocked"],
            }
        ],
    )
    return outputs


def run(
    mode,
    f,
    prior,
    part,
    pn,
    an,
    rn,
    hints,
    att,
    prev,
    lab,
    literal=False,
    *,
    extra=(),
    meter=None,
):
    args = (f, prior, part, pn, an, rn)
    projected = readings(args, lab)
    records = ground(*args, hints, lab, readings=projected)
    jobs = prepare_records(records, part, att, lab, prev, lab / "output")
    diagnostic(*args, lab, readings=projected)
    for row in csv_rows(rn / "manifest.csv"):
        if row["file"] in ("fields.csv", "picks.csv"):
            assert sha(rn / "predictions" / row["file"]) == row["sha256"]
    previous = load(hints / "plans.json")
    current = load(lab / "plans.json")
    assert len(current) == len(previous) == 200
    cached = read_codes(rn / "predictions/picks.csv")
    for name, item in current.items():
        assert (
            item["ids"] == previous[name]["ids"]
            and item["plain"] == previous[name]["plain"]
        )
        assert not item["plain"] or item["plain"] in cached
    if literal:
        cached.update(read_codes(lab.parent / "changes.csv"))
    for path in extra:
        cached.update(read_codes(path))
    fresh = {k: v for k, v in jobs.items() if k not in cached}
    path = lab / "changes.csv"
    if mode == "live":
        if fresh:
            infer(meter or (lab.parent if literal else lab), fresh, path)
        else:
            path.write_text("request,code\n")
    else:
        assert mode == "replay"
    new = read_codes(path)
    assert set(new) == set(fresh)
    merged = cached | new
    save(lab / "picks.csv", [{"request": k, "code": merged[k]} for k in jobs])
    save(
        lab / "output" / "reuse.csv",
        [{"unique": len(jobs), "cached": len(jobs) - len(fresh), "fresh": len(fresh)}],
    )


if __name__ == "__main__":
    assert sys.argv[2] in ("numbered", "literal")
    run(sys.argv[1], *map(Path, sys.argv[3:]), literal=sys.argv[2] == "literal")
