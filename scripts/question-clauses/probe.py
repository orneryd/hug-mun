"""Synthetic polarity probes and clock attachments. No authored answer keys used."""

import csv
import re
import sys
from pathlib import Path

from dated_clause import CLOCK, read
from parse_dates import parse

CASES = [
    ("Mara completed the repair on May 3.", "statement", "completed"),
    (
        "Mara completed the repair on May 3, can you check the cost?",
        "statement",
        "completed",
    ),
    ("Did Mara complete the repair on May 3?", "question", "completed"),
    (
        "What did the repair that Mara completed on May 3 cost?",
        "presupposed",
        "completed",
    ),
    (
        "Mara did not complete the repair on May 3.",
        "negative_or_cancelled",
        "completed",
    ),
    (
        "If Mara completed the repair on May 3, when would I pay?",
        "conditional",
        "completed",
    ),
    ("Mara said she completed the repair on May 3.", "review", "completed"),
    ("The repair was scheduled for May 3.", "constraint_or_other", "scheduled"),
    ("Was the repair scheduled for May 3?", "question", "scheduled"),
    ("The repair was due by May 3.", "constraint_or_other", "deadline"),
    ("Mara completed the repair before May 3.", "constraint_or_other", "by_bound"),
    ("I heard that Mara completed the repair on May 3.", "embedded", "completed"),
    ("Mara arrived on May 3, what should I do next?", "statement", "occurred"),
    ("Will Mara arrive on May 3?", "question", "scheduled"),
    ("Mara arrived on May 3 and will leave on May 7.", "statement", "occurred"),
    (
        "Mara completed the repair on May 3 and the pickup was scheduled for May 7.",
        "statement",
        "completed",
    ),
]


def probes(notes, out, classify=read):
    with (notes / "temporal-agreement/reports.csv").open() as f:
        reports = list(csv.DictReader(f))
    controls = CASES + [
        ("We may finish on April 1.", "conditional", "scheduled"),
        ("We arrived on April 1, could you confirm the fee?", "statement", "occurred"),
        ("The contract was signed on May 2.", "statement", "occurred"),
        ("The contract may be signed on May 2.", "conditional", "scheduled"),
        ("Was the permit approved on June 1?", "question", "occurred"),
        ("The pickup is scheduled for August 4.", "mention", "scheduled"),
        ("We did not visit on May 3.", "negative_or_cancelled", "occurred"),
        ("I paid on March 4. No change was due.", "statement", "occurred"),
    ]

    # Use the same sentence segmentation as the BEAM intake before scope checks.
    def dated_sentence(text, pattern):
        return next(
            (s for s in re.split(r"(?<=[.!?;])\s+", text) if pattern.search(s)), text
        )

    dates = re.compile(r"(?:March|April|May|June|August) \d+")
    texts = [dated_sentence(r[0], dates) for r in controls] + [
        dated_sentence(r["text"], CLOCK) for r in reports
    ]
    tests = []
    police = []
    for j, (text, ts) in enumerate(zip(texts, parse(texts), strict=True)):
        if j < len(controls):
            _, mode, role = controls[j]
            a, b = dates.search(text).span()
            r = classify(
                ["case", "date", None, "unknown", "qualified", None, text, a, b], ts
            )
            assert r["value"] is None
            tests.append(
                {
                    "text": controls[j][0],
                    "expected_mode": mode,
                    "expected_role": role,
                    "mode": r["mode"],
                    "role": r["role"],
                    "false_statement": int(
                        r["mode"] == "statement" and mode != "statement"
                    ),
                }
            )
        else:
            row = reports[j - len(controls)]
            frames = [
                classify(
                    [
                        row["id"],
                        "clock",
                        None,
                        "unknown",
                        "unbound",
                        None,
                        text,
                        *m.span(),
                    ],
                    ts,
                )
                for m in CLOCK.finditer(text)
            ]
            assert all(f["value"] is None for f in frames)
            police.append(
                {
                    "id": row["id"],
                    "clocks": len(frames),
                    "mode": "|".join(r["mode"] for r in frames),
                    "role": "|".join(r["role"] for r in frames),
                }
            )
    for name, data in [("controls", tests), ("clock", police)]:
        with (out / (name + ".csv")).open("w") as f:
            w = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(data)


if __name__ == "__main__":
    probes(*map(Path, sys.argv[1:]))
