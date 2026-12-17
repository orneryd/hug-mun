"""End-to-end language checks kept separate from exact attestation fixtures."""

import json
import sys
from pathlib import Path

from frame_controls import EXAMPLES

# One focal action or observation per case. A goal can be reported without occurring.
PAIRS = [
    ("Please repair my bike.", "request", "unknown", "unknown", "unknown"),
    ("I plan to repair my bike.", "plan", "unknown", "unknown", "unknown"),
    ("Did you repair my bike?", "question", "unknown", "unknown", "unknown"),
    (
        "If I repaired my bike, I could ride it.",
        "conditional",
        "unknown",
        "unknown",
        "unknown",
    ),
    ("I might repair my bike.", "uncertain", "unknown", "unknown", "unknown"),
    ("Example: I repaired my bike.", "example", "unknown", "unknown", "unknown"),
    ("I never attempted the repair.", "report", "denied", "unknown", "unknown"),
    ("I did not repair my bike.", "report", "denied", "unknown", "unknown"),
    ("I tried to repair my bike.", "report", "happened", "unknown", "unknown"),
    (
        "I attempted the repair unsuccessfully.",
        "report",
        "happened",
        "failure",
        "unknown",
    ),
    ("My repair attempt failed.", "report", "happened", "failure", "unknown"),
    ("The repair was partially successful.", "report", "happened", "mixed", "unknown"),
    ("The repair succeeded.", "report", "happened", "success", "unknown"),
    ("I successfully inspected my bike.", "report", "happened", "success", "unknown"),
    ("The intervention had no effect.", "report", "happened", "unknown", "unchanged"),
    (
        "The repair attempt failed and the bike remained unchanged.",
        "report",
        "happened",
        "failure",
        "unchanged",
    ),
    (
        "The repair failed and damaged the frame.",
        "report",
        "happened",
        "failure",
        "changed",
    ),
    (
        "The repair succeeded and restored braking.",
        "report",
        "happened",
        "success",
        "changed",
    ),
    (
        "I tried to repair my bike but it didn't work.",
        "report",
        "happened",
        "failure",
        "unknown",
    ),
    (
        "The measurement increased from 20 to 25.",
        "report",
        "happened",
        "unknown",
        "changed",
    ),
    ("I will try to fix my bike tomorrow.", "plan", "unknown", "unknown", "unknown"),
    ("I didn't try to repair it.", "report", "denied", "unknown", "unknown"),
    ("The test was not successful.", "report", "happened", "failure", "unknown"),
    (
        "I tried to update the system but nothing changed.",
        "report",
        "happened",
        "unknown",
        "unchanged",
    ),
]


def parse(path):
    import observations

    observations.init()
    texts = [q for _, q in EXAMPLES] + [r[0] for r in PAIRS]
    path.write_text(
        json.dumps(
            [
                list(observations.extract(i, observations.nlp(q)))
                for i, q in enumerate(texts, 1)
            ]
        )
    )


def run(path, out):
    from collections import Counter

    from clauses import NOTES, csv_rows
    from event_frames import classifier
    from measure import save
    from occurrence import event, extract, gate

    base = csv_rows(NOTES / "event-frames" / "controls.csv")
    parsed = json.loads(path.read_text())
    assert len(parsed) == len(EXAMPLES) + len(PAIRS)
    original = []
    rows = []
    with gate() as execute, classifier() as assign:
        for i, spans in enumerate(parsed):
            prior = i < len(EXAMPLES)
            q = EXAMPLES[i][1] if prior else PAIRS[i - len(EXAMPLES)][0]
            batch = [extract("synthetic", r, q) for r in spans]
            events = [event(j, p["source"], c) for j, (p, c) in enumerate(batch, 1)]
            results = execute(events)["rows"]
            assert len(results) == len(batch) > 0
            decisions = [x[1][0] for x in results]
            if prior:
                keys = assign([p for p, _ in batch])
                assert (
                    bool(base[i]["classified"]) == any(keys) and q == base[i]["example"]
                )
                expected = bool(EXAMPLES[i][0])
                now = any(
                    k and d["occurrence"] == "happened"
                    for k, d in zip(keys, decisions, strict=True)
                )
                original.append(
                    {
                        "example": q,
                        "expected": int(expected),
                        "frame": int(any(keys)),
                        "occur": int(now),
                    }
                )
                continue
            # Score all four labels on a single span. Do not combine clauses to improve a score.
            ref = PAIRS[i - len(EXAMPLES)][1:]
            actual = [
                (c["intent"], d["occurrence"], d["outcome"], d["impact"])
                for (_, c), d in zip(batch, decisions, strict=True)
            ]
            chosen = next((a for a in actual if a[1] != "unknown"), actual[0])
            row = {
                "example": q,
                "spans": len(actual),
                "exact": int(ref == chosen),
                "all_spans": json.dumps(actual),
            }
            for k, want, got in zip(
                ("intent", "occurrence", "outcome", "impact"), ref, chosen, strict=True
            ):
                row[k + "_expected"] = want
                row[k] = got
            rows.append(row)
    save(out / "prior-controls.csv", original)
    save(out / "controls.csv", rows)
    print(Counter(r["exact"] for r in rows))


if __name__ == "__main__":
    if sys.argv[1] == "parse":
        parse(Path(sys.argv[2]))
    else:
        run(Path(sys.argv[2]), Path(sys.argv[3]))
