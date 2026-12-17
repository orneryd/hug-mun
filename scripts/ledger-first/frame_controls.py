"""Synthetic source-to-key challenges. No BEAM inputs or scoring references."""

import json
import sys
from pathlib import Path

# One intended proposition per example. A blank label means abstain.
EXAMPLES = [
    ("A", "Coverage for the payment service is 78%."),
    ("A", "Coverage for the payment service is 82%."),
    ("B", "Coverage for the core services is 85%."),
    ("C", "Accuracy for the payment service is 78%."),
    ("", "Is coverage for the payment service 82%?"),
    ("", "Coverage for the payment service might reach 82%."),
    ("", "Coverage for the payment service is not 82%."),
    ("", "Coverage for the payment service went from 78% to 82%."),
    ("", "My goal for the payment service is 90% coverage."),
    ("", "Coverage is now 88%."),
    ("D", "Weight of the parcel is 4 kg."),
    ("D", "Weight of the parcel is 6 kg."),
    ("E", "Weight of the parcel is 6 lb."),
    ("F", "Weight of the suitcase is 6 kg."),
    ("G", "I repaired my mountain bike."),
    ("G", "I fixed my mountain bike."),
    ("H", "I fixed my road bike."),
    ("I", "I bought my mountain bike."),
    ("", "They repaired it."),
    ("", "I plan to repair my mountain bike."),
    ("", "I did not repair my mountain bike."),
    ("", "Did I repair my mountain bike?"),
    ("", "If I repaired my mountain bike, I could ride it."),
    ("", "Repair my mountain bike."),
]


def parse(path):
    import observations

    observations.init()
    path.write_text(
        json.dumps(
            [
                list(observations.extract(i, observations.nlp(q)))
                for i, (_, q) in enumerate(EXAMPLES, 1)
            ]
        )
    )


def run(path, out):
    from event_frames import classifier, propose
    from measure import save

    rows = []
    keys = []
    with classifier() as classify:
        for (label, q), records in zip(
            EXAMPLES, json.loads(path.read_text()), strict=True
        ):
            batch = [
                propose("synthetic", r, q[r["start"] : r["stop"]]) for r in records
            ]
            accepted = [k for k in classify(batch) if k]
            assert len(accepted) <= 1
            if accepted and accepted[0] not in keys:
                keys.append(accepted[0])
            rows.append(
                {
                    "example": q,
                    "intended": label,
                    "classified": keys.index(accepted[0]) + 1 if accepted else "",
                    "modes": " ".join(p["mode"] for p in batch),
                    "subject": accepted[0]["subject"] if accepted else "",
                    "category": accepted[0]["category"] if accepted else "",
                    "unit": accepted[0]["unit"] if accepted else "",
                }
            )
    save(out / "controls.csv", rows)


if __name__ == "__main__":
    if sys.argv[1] == "parse":
        parse(Path(sys.argv[2]))
    else:
        run(Path(sys.argv[2]), Path(sys.argv[3]))
