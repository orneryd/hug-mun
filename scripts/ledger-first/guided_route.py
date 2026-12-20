"""Choose one sealed policy using question text alone. No model or case metadata."""

import re
import sys
from pathlib import Path
from statistics import mean

from clauses import csv_rows
from guided_events import STUDY
from layout_audit import compare
from measure import save, sha
from reader import load

REPLY = re.compile(
    r"\b(?:you(?:'ve| have| had)?(?: previously| earlier| once)? "
    r"(?:said|told|recommended|suggested|advised|gave|mentioned|provided|shared|explained|proposed|wrote)"
    r"|(?:did|had) you (?:say|tell|recommend|suggest|advise|give|mention|provide|share|explain|propose|write)"
    r"|your (?:earlier |previous |initial )?(?:responses?|replies|answers?|suggestions?|advice|recommendations?|tips?|feedback)"
    r"|we (?:discussed|talked|covered|decided|agreed|planned)"
    r"|our (?:discussion|conversation|chat)s?)\b",
    re.IGNORECASE,
)
SEQUENCE = re.compile(
    r"\b(?:chronolog\w+|timeline|sequence|in order|order of|earliest|latest to|first to last)\b",
    re.IGNORECASE,
)


def choose(q, chronological):
    if REPLY.search(q):
        return "paired"
    if chronological and SEQUENCE.search(q):
        return "opening"
    return "joint"


def time_first(q):
    """Timeline takes precedence over joint discussion, except for direct reply requests."""
    if SEQUENCE.search(q) and not any(
        hit[0].casefold().startswith(("you", "did you", "had you"))
        for hit in REPLY.finditer(q)
    ):
        return "opening"
    return choose(q, True)


def route(s, out):
    rows = []
    for file in sorted((out / "pack").glob("*.json")):
        items = load(s / "beam-m3-2026-12-17/data" / file.stem / "blind.json")
        for i, item in enumerate(items, 1):
            q = item["question"]
            rows.append(
                {
                    "name": f"{file.stem}-{i}",
                    "speaker": choose(q, False),
                    "speaker_time": choose(q, True),
                    "time_first": time_first(q),
                }
            )
    assert len({r["name"] for r in rows}) == len(rows) == 2000
    save(out / "routes.csv", rows)


def score(notes, out):
    assert sha(out / "routes.csv") == sha(notes / STUDY / "routes.csv")
    choices = csv_rows(out / "routes.csv")
    names = [r["name"] for r in choices]
    role = {
        (r["name"], r["method"]): r for r in csv_rows(out / "replies/role-cases.csv")
    }
    measures = {}
    for folder in (out, out / "replies"):
        for row in csv_rows(folder / "evidence.csv"):
            key = row["name"], row["method"]
            if row["status"] == "valid":
                ok = int(row["present"] == row["refs"])
                if key in role:
                    assert int(role[key]["complete"]) == ok
                elif row["method"] == "opening":
                    role[key] = {"source": "valid", "complete": ok}
            elif row["status"] == "nonuser" and row["method"] == "opening":
                role[key] = {"source": "nonuser", "complete": 0}
            measures[key] = row
    scores = {
        (r["name"], r["method"]): r
        for folder in (out, out / "replies")
        for r in csv_rows(folder / "ordering.csv")
    }
    result = []
    for policy in (
        "joint",
        "paired",
        "opening",
        "speaker",
        "speaker_time",
        "time_first",
    ):
        actions = {r["name"]: r.get(policy, policy) for r in choices}
        events = {}
        counts = {"valid": 0, "nonuser": 0}
        total = 0
        for n in names:
            key = n, actions[n]
            if key in role:
                counts[role[key]["source"]] += int(role[key]["complete"])
            if key in scores:
                row = scores[key]
                total += int(row["strict"])
                events[n] = (
                    int(scores[n, "joint"]["strict"]) / int(row["targets"]),
                    int(row["strict"]) / int(row["targets"]),
                )
        assert len(events) == 200
        row = {
            "policy": policy,
            "paired": list(actions.values()).count("paired"),
            "opening": list(actions.values()).count("opening"),
            **counts,
            "both": sum(counts.values()),
            "strict": total,
            **compare(events),
        }
        for version in ("original", "corrected"):
            data = [measures[n, actions[n]] for n in names]
            terms = [
                int(r[version]) / int(r[version + "_available"])
                for r in data
                if r["status"] == "valid" and int(r[version + "_available"])
            ]
            assert len(terms) == 1356
            row[version] = mean(terms)
        result.append(row)
    save(out / "policy.csv", result)


if __name__ == "__main__":
    {"route": route, "score": score}[sys.argv[1]](*map(Path, sys.argv[2:]))
