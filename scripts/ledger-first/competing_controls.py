"""Designed transfer probes after the geometry example. No further rule tuning."""

import sys
from pathlib import Path

from competing import extract
from competing_guard import competing_counts
from endpoint_refs import fragments
from measure import save
from neighbor_trial import proof

# These are probes of an abstention condition. False means this specific
# ambiguity should not be raised, not that we can safely answer the question.
CASES = [
    (
        "gallery",
        "send landscape prints",
        "I will send 3 landscape prints by May 6.",
        "I will send 7 landscape prints by June 9.",
        True,
    ),
    (
        "count in question",
        "send 3 landscape prints",
        "I will send 3 landscape prints by May 6.",
        "I will send 7 landscape prints by June 9.",
        False,
    ),
    (
        "words",
        "deliver music lessons",
        "I will deliver four music lessons by May 6.",
        "I will deliver seven music lessons by May 8.",
        True,
    ),
    (
        "singular plural",
        "repair school bicycles",
        "I will repair 1 school bicycle by May 6.",
        "I will repair 7 school bicycles by May 8.",
        True,
    ),
    (
        "different quantity kind",
        "repair school bicycles",
        "I will repair 3 school bicycles by May 6.",
        "I will repair 7 school desks by May 8.",
        False,
    ),
    (
        "deadline tie",
        "repair school bicycles",
        "I will repair 3 school bicycles by May 6.",
        "I will repair 7 school bicycles by May 6, 2025.",
        False,
    ),
    (
        "different years",
        "repair school bicycles",
        "I will repair 3 school bicycles by May 6, 2024.",
        "I will repair 7 school bicycles by May 6, 2025.",
        True,
    ),
    (
        "actor specified",
        "Alex will fit kitchen cabinets",
        "Alex will fit 3 kitchen cabinets by May 6.",
        "Sam will fit 7 kitchen cabinets by May 8.",
        False,
    ),
    (
        "negated",
        "fit kitchen cabinets",
        "I will fit 3 kitchen cabinets by May 6.",
        "I will not fit 7 kitchen cabinets by May 8.",
        False,
    ),
    (
        "replacement",
        "ship library books",
        "I will ship 3 library books by May 6.",
        "Correction: I will ship 7 library books by May 8.",
        False,
    ),
    (
        "alternative deadline phrasing",
        "ship library books",
        "I will ship 3 library books before May 6.",
        "I will ship 7 library books before May 8.",
        True,
    ),
    (
        "different month stated in question",
        "ship library books in June",
        "I will ship 3 library books in May by May 6.",
        "I will ship 7 library books in June by June 8.",
        False,
    ),
    (
        "different entity",
        "replace bicycle tires",
        "I will replace 3 bicycle tires by May 6.",
        "I will replace 7 bicycle chains by May 8.",
        False,
    ),
    (
        "same description",
        "replace bicycle tires",
        "I will replace 3 bicycle tires by May 6.",
        "I will replace 3 bicycle tires by May 6.",
        False,
    ),
    (
        "same action",
        "replace bicycle tires",
        "I will replace 3 bicycle tires by May 6.",
        "I will replace 7 bicycle tires by May 8.",
        True,
    ),
]


def controls(out):
    records = []
    requests = []
    results = []
    for name, phrase, left, right, expected in CASES:
        question = (
            "How many days between when I ordered supplies and when "
            + (phrase if phrase.startswith("Alex ") else "I plan to " + phrase)
            + "?"
        )
        target = fragments(question)[1]
        trace = []
        items = list(extract({1: left, 2: right}, [1, 2]))
        pair = competing_counts(target, items, trace)
        requests.append({"gap": 10, "rows": [x for x, _ in trace]})
        results.append([[x for _, x in trace], None if pair else 10])
        records.append(
            {
                "example": name,
                "ask_expected": int(expected),
                "ask": int(bool(pair)),
                "matched": int(bool(pair) == expected),
            }
        )
    assert proof("Competing", requests) == results
    save(out / "controls.csv", records)


if __name__ == "__main__":
    controls(Path(sys.argv[1]))
