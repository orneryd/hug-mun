"""Route a related phrase without passing its calendar value to another action."""

import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from clauses import csv_rows
from endpoint_refs import fragments
from measure import save, sha
from neighbor_trial import proof
from reader import load

ACTION = r"\b(?:prepar(?:e|ing|ation)|train(?:ing)?|study(?:ing)?|practic(?:e|ing)|show(?:ed)? interest|invit(?:e|ed|ation)|attend(?:ed|ing)?|check(?:ed)? in|register(?:ed)?|pay|paid)\b"
ORIGINAL = r"\b(?:originally|initially)\s+(?:booked|scheduled|planned)\b"
REPLACEMENT = r"\b(?:rescheduled|postponed|moved)\s+(?:it\s+)?(?:to|for)\b"
BLOCK = r"\b(?:not|no|never|if|unless|maybe|perhaps|might|could|would|should|or|\w+n['’]t)\b"


def features(ref, other, role, candidates, nominated, accepted):
    return {
        "candidates": candidates,
        "nominated": nominated,
        "linkedAction": bool(re.search(ACTION, ref, re.IGNORECASE)),
        "originalPlan": bool(re.search(ORIGINAL, ref, re.IGNORECASE)),
        "replacement": bool(
            re.search(REPLACEMENT, other, re.IGNORECASE)
            and re.search(r"\bit\b", other, re.IGNORECASE)
        ),
        "uncertain": bool(re.search(BLOCK, ref + " " + other, re.IGNORECASE)),
        "requested": role,
        "accepted": accepted,
    }


def route(x):
    if x["accepted"] or x["candidates"] != 1 or not x["nominated"] or x["uncertain"]:
        return "skip"
    if x["linkedAction"]:
        return "separate"
    if x["originalPlan"] and x["replacement"] and x["requested"] == 3:
        return "clarify"
    return "retain" if x["requested"] == 4 else "separate"


def run(source, packets, out):
    for f in csv_rows(source / "frozen.csv"):
        assert sha(source / f["file"]) == f["sha256"]
    hits = defaultdict(set)
    for r in csv_rows(source / "trace.csv"):
        if r["method"] == "titles" and r["context"] == "1":
            hits[r["name"], r["arm"], r["side"]].add(r["uid"])
    questions = load(packets)
    evidence = []
    rows = []
    for decision in csv_rows(source / "decisions.csv"):
        if decision["method"] != "titles":
            continue
        name, arm = decision["name"], decision["arm"]
        refs = fragments(questions[name]["question"]) or ("", "")
        for j, side in enumerate("AB"):
            ids = hits[name, arm, side]
            x = features(
                refs[j],
                refs[1 - j],
                int(decision["role" + side]),
                len(ids),
                decision["lead" + side] in ids,
                decision["id" + side] != "0",
            )
            evidence.append(x)
            rows.append(
                {
                    "name": name,
                    "arm": arm,
                    "side": side,
                    "ids": " ".join(sorted(ids)),
                    **{k: int(v) for k, v in x.items()},
                    "route": route(x),
                }
            )
    assert len(rows) == 1200
    assert proof("ActionDate", evidence) == [r["route"] for r in rows]
    save(out / "routing.csv", rows)
    save(
        out / "frozen.csv",
        [{"file": "routing.csv", "sha256": sha(out / "routing.csv")}],
    )
    summary = []
    for arm in ("plain", "prior", "constrained"):
        group = [r for r in rows if r["arm"] == arm]
        counts = Counter(r["route"] for r in group)
        assert len(group) == 400
        summary.append(
            {
                "arm": arm,
                "endpoints": len(group),
                "related": sum(bool(r["ids"]) for r in group),
                **{k: counts[k] for k in ("skip", "separate", "clarify", "retain")},
            }
        )
    save(out / "summary.csv", summary)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
