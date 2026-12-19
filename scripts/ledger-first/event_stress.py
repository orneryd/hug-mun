"""Post-score synthetic counterexamples and independent relay-policy replay."""

import re
import sys
from pathlib import Path

from clauses import csv_rows
from event_evidence import identity, resolve
from group_compare import keyed
from measure import save
from neighbor_trial import proof
from specialist_extract import fictional

# Synthetic fixtures assign the intended identity explicitly. No fitting or exclusions.
BASE = "I have an interview at Elm Hall on TARGET"
PAIRS = [
    (
        "reminder",
        BASE,
        "Remember that I've got an interview at Elm Hall on TARGET",
        True,
    ),
    ("paraphrase", BASE, "My interview at Elm Hall is on TARGET", True),
    ("different venue", BASE, "I have an interview at Oak Hall on TARGET", False),
    ("different activity", BASE, "I have an audition at Elm Hall on TARGET", False),
    (
        "explicit repetition",
        BASE,
        "I have another interview at Elm Hall on TARGET",
        False,
    ),
    ("separate booking IDs", BASE + " , booking P12", BASE + " , booking G96", False),
    ("separate start times", BASE + " , at 9 AM", BASE + " , at 4 PM", False),
    (
        "modifier before date",
        "I have a panel interview at Elm Hall on TARGET",
        BASE,
        False,
    ),
]


def stress(out, identify=identity):
    rows = []
    cases = []
    for case, left, right, same in PAIRS:
        shared = identify(1, 1, left) == identify(1, 2, right)
        first = {"uid": 1, "event": 1, "role": 4, "stamp": 510, "fits": True}
        other = first | {"uid": 2, "event": 1 if shared else 2}
        q = {"xs": [first, other], "group": True, "focus": True, "lead": 1}
        cases.append(q)
        rows.append(
            {
                "case": case,
                "expected_shared": int(same),
                "grouped": int(shared),
                "resolved": resolve(**q)[0],
            }
        )
    assert proof("EventEvidence", cases) == [resolve(**c) for c in cases]
    save(out / "stress.csv", rows)


def relays(gn, base, out):
    reports, _ = fictional(gn)
    ids = {r["id"]: i for i, r in enumerate(reports, 1)}
    times = {r["id"]: int(r["received"]) for r in reports}
    proposed = {
        r["report"]: r
        for r in csv_rows(base / "output/citations.csv")
        if r["mode"] == "full"
    }
    observed = keyed(out / "origins.csv", "report", "arm")
    rows = []
    expected = []
    for r in sorted(reports, key=lambda r: int(r["received"])):
        i = r["id"]
        link = proposed.get(i, {})
        j = link.get("proposed")
        named = bool(
            j
            and j
            in re.findall(
                r"\b(?:repeating|relaying|quoting|citing)\s+(\w+)",
                r["text"],
                re.IGNORECASE,
            )
        )
        prior = (
            observed[j, "arrival"]["root"] if j in ids and times[j] < times[i] else None
        )
        rows.append(
            {
                "uid": ids[i],
                "root": ids.get(prior, 0),
                "received": times[i],
                "cited": times.get(j, 0),
                "retained": link.get("retained") == "1",
                "named": named,
            }
        )
        actual = observed[i, "arrival"]["root"]
        assert actual == observed[i, "final"]["root"]
        expected.append(ids[actual])
    assert proof("EventOrigin", rows) == expected


if __name__ == "__main__":
    gn, base, out = map(Path, sys.argv[1:])
    relays(gn, base, out)
    stress(out)
