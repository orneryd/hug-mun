"""Controlled input fields, local binary reviewer and adversarial votes."""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "constraint-ingest"))
from trial import execute, trial


def cases():
    # All dates are January day boundaries. No previous record IDs in inputs.
    result = []
    for name, lo, hi in [
        ("whole", 4, 8),
        ("inside", 5, 7),
        ("left", 4, 6),
        ("right", 6, 8),
        ("crossing", 7, 9),
        ("ambiguous", 5, 7),
        ("unauthorized", 5, 7),
        ("stale", 5, 7),
        ("rumor", 5, 7),
        ("duplicate", 5, 7),
        ("inverted", 7, 5),
        ("cardinality", 8, 20),
    ]:
        old = "broken" if name == "stale" else "testing"
        new = "testing" if name == "duplicate" else "paused"
        explicit = name not in ("rumor", "cardinality")
        prefix = "Correction." if explicit else "Someone thinks"
        text = f"{prefix} Bike X status was {new} instead of {old} from Jan {lo} up to Jan {hi}."
        if name == "cardinality":
            text = "Someone thinks Bike X currently has a second status."
        result.append(
            {
                "id": name,
                "lo": lo,
                "hi": hi,
                "old": old,
                "value": new,
                "subject": "Bike X",
                "facet": "status",
                "explicit": explicit,
                "authorized": name != "unauthorized",
                "second": name == "ambiguous",
                "pointer": name == "cardinality",
                "text": text,
            }
        )
    return result


def check(rows):
    for r in rows:
        k = r["id"]
        allowed = k in {"whole", "inside", "left", "right"}
        assert r["error"] == (
            "CARDINALITY" if k == "cardinality" else "TEMPORAL_NO_OVERLAP"
        )
        assert r["applied"] == (allowed and r["advice"] == "CORRECT")
        assert r["matches"] == (
            2
            if k == "ambiguous"
            else 0
            if k in {"inverted", "stale", "crossing", "cardinality"}
            else 1
        )
        assert (
            r["days"]
            == (
                "4 5 6 7"
                if k == "whole"
                else "4 5"
                if k == "left"
                else "6 7"
                if k == "right"
                else "5 6"
            )
            if r["applied"]
            else not r["days"]
        )


if __name__ == "__main__":
    probe, folder, model = map(Path, sys.argv[1:])
    data = cases()
    os.environ.pop("PRIOR_BROAD", None)
    check(trial(probe, folder, model, True, data))
    for name, label in [("yes", "CORRECT"), ("no", "HOLD")]:
        check(
            execute(probe, folder / name, {p["id"]: label for p in data}, reports=data)
        )

    os.environ["PRIOR_BROAD"] = "1"
    execute(probe, folder / "broad", {p["id"]: "CORRECT" for p in data}, reports=data)
