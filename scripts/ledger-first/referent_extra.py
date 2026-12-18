"""Post hoc abstract-object diagnostic and correction history demonstration."""

import re
import sys
from collections import Counter
from pathlib import Path

from assertion_trial import read_index
from assertion_walk import evaluate
from clauses import csv_rows
from endpoint_refs import fragments
from independent_gate import accepts
from measure import save, sha
from neighbor_trial import proof
from reader import load
from referent_controls import fixture
from referent_ingest import answers, history, ingest
from referent_trial import bind, resolve
from resolve_audit import labels

STORY = (
    "My colleague is Kai. I met him at work on May 5, 2024."
    "|Correction: I meant my colleague Omar, not my colleague Kai because I checked the calendar."
    "|Correction: I meant my colleague Kai, not my colleague Omar."
    "|Correction: I meant my colleague Jay, not my colleague Omar."
)


def demo(notes):
    ledger, events = fixture(STORY)
    key = next(iter(ledger))
    case = ledger[key]["case"]
    assert proof("Referents", [case]) == [answers(case)]
    rows = []
    for tick, event in enumerate([None, *events], 1):
        h = history(ledger, events, key, tick)
        rows.append(
            {
                "report": tick,
                "text": STORY.split("|")[tick - 1],
                "current": h["value"],
                "edits": len(h["changes"]),
                "id": key if not event else event["id"],
                "corrects": event and event["CORRECTS"],
                "supersedes": event and event["SUPERSEDES"],
                "reason": event and event["reason"],
            }
        )
    assert [x["current"] for x in rows] == [
        "colleague:kai",
        "colleague:omar",
        "colleague:kai",
        "colleague:kai",
    ]
    assert [x["edits"] for x in rows] == [0, 1, 2, 2]
    save(notes / "example.csv", rows)


def extra(f, prior, prev, lab, base, notes):
    demo(notes)
    cues = Counter()
    cases = []
    walks = []
    records = []
    ranks = load(prev / "ranks.json")
    questions = load(prev / "split/packets.json")
    baseline = {
        r["name"]: r for r in csv_rows(lab / "decisions.csv") if r["arm"] == "revisions"
    }
    for row in csv_rows(prior / "inventory.csv"):
        scope = row["scope"]
        path = f / "inputs" / (scope + ".json")
        assert sha(path) == row["input"]
        raw = dict(load(path))
        idx = read_index(prior, row)
        ledger, events = ingest(scope, raw, idx, include_abstract=True)
        cases.extend(x["case"] for x in ledger.values())
        pronouns = {r["case"]["tick"] for r in ledger.values()}
        prevturn = None
        for t, s in sorted(raw.items()):
            m = re.search(
                r"\b(correction|I meant|I was wrong|to correct)\b", s, re.IGNORECASE
            )
            if m:
                cues[m[1].lower()] += 1
                cues["after_pronoun"] += int(prevturn in pronouns)
            prevturn = t
        index = bind(idx, {"ledger": ledger, "events": events}, True)
        for j in (1, 2):
            name = f"{scope}-{j}"
            refs = fragments(questions[name]["question"])
            if not refs:
                continue
            case, picks = resolve(
                scope, refs, [ranks[name + k]["rrf"] for k in "AB"], index
            )
            walks.append(case)
            for side, (info, x) in zip("ab", picks, strict=True):
                key = x["key"] if accepts(info) else ""
                records.append(
                    {
                        "name": name,
                        "side": side,
                        "before": baseline[name][side],
                        "after": key,
                        "turn": info["turn"] if key else "",
                        "days": evaluate(case) or "",
                    }
                )
    assert proof("Referents", cases) == [answers(c) for c in cases]
    assert proof("AssertionWalk", walks) == [evaluate(t) for t in walks]
    gold = {n: g for n, _, _, g in labels(base)}
    for r in records:
        g = gold[r["name"]]
        r["cited"] = (
            int(r["turn"] in g["ab".index(r["side"])]) if r["turn"] and g else ""
        )
    save(notes / "abstract.csv", records)
    save(
        notes / "cue-counts.csv",
        [
            {"cue": k, "count": cues[k]}
            for k in (
                "correction",
                "i meant",
                "i was wrong",
                "to correct",
                "after_pronoun",
            )
        ],
    )
    print(
        "changed",
        [
            (r["name"], r["side"], r["cited"])
            for r in records
            if r["before"] != r["after"]
        ],
    )
    print("chains", sum(bool(r["days"]) for r in records) // 2, "cues", cues)


if __name__ == "__main__":
    extra(*map(Path, sys.argv[1:]))
