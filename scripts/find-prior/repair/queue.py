"""One stream, two out-of-order decisions, a second revision and invalid attempts."""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "constraint-ingest"))
import trial


def stream():
    data = []
    for name, lo, hi, old, new in [
        ("delayed", 5, 7, "testing", "blocked"),
        ("first", 4, 8, "testing", "paused"),
        ("second", 5, 7, "paused", "inspected"),
        ("obsolete", 5, 7, "testing", "pending"),
        ("crossing", 4, 7, "paused", "fixed"),
        ("repeat", 5, 7, "inspected", "inspected"),
        ("rumor", 5, 7, "inspected", "lost"),
        ("denied", 5, 7, "inspected", "missing"),
        ("reversed", 7, 5, "inspected", "ready"),
        ("future", 9, 15, "ready", "missing"),
        ("pointer", 8, 31, "ready", "missing"),
    ]:
        explicit = name not in ("rumor", "pointer")
        prefix = "Correction to the previous report." if explicit else "Someone thinks"
        text = f"{prefix} Bike X status was {new} instead of {old} from Jan {lo} up to Jan {hi}."
        if name == "pointer":
            text = "Someone thinks Bike X currently has another status."
        data.append(
            {
                "id": name,
                "lo": lo,
                "hi": hi,
                "old": old,
                "value": new,
                "subject": "Bike X",
                "facet": "status",
                "explicit": explicit,
                "authorized": name != "denied",
                "pointer": name == "pointer",
                "text": text,
            }
        )
    return data


def check(rows):
    by = {r["id"]: r for r in rows}
    assert len(by) == len(rows) == len(stream())
    expected = {}
    if by["first"]["advice"] == "CORRECT":
        expected["first"] = (4, "past")
        if by["second"]["advice"] == "CORRECT":
            expected["second"] = (2, "first")
    elif by["delayed"]["advice"] == "CORRECT":
        expected["delayed"] = (2, "past")
    for r in rows:
        k = r["id"]
        assert r["error"] == (
            "CARDINALITY" if k == "pointer" else "TEMPORAL_NO_OVERLAP"
        )
        assert (r["decision"] == "approved") == (k in expected)
        assert r["changed"] == expected.get(k, (0, None))[0]
        if k in expected:
            assert r["prior"] == expected[k][1]
        else:
            assert r["version"] == r["checked"]
        if k == "delayed" and r["advice"] == "CORRECT" and "first" in expected:
            assert (
                r["snapshot"]
                and r["decision"] == "stale"
                and r["checked"] == "revision-first"
            )
        assert r["decided"] == ("2026-01-11" if k == "delayed" else r["received"])


if __name__ == "__main__":
    probe, folder, model = map(Path, sys.argv[1:])
    data = stream()
    folder.mkdir()
    os.environ["REVIEW_POLICY"] = "segments"
    for mode, label in [("yes", "CORRECT"), ("no", "HOLD")]:
        os.environ["REVIEW_SOURCE"] = "forced-" + mode
        check(
            trial.execute(
                probe, folder / mode, {p["id"]: label for p in data}, reports=data
            )
        )
    trial.PROMPT = """Review the proposed change to Bike X status. Dates are in January 2026. The end is exclusive. Use the listed state periods to interpret the original message. HOLD for rumors, reversed dates, an incorrect old state, multiple periods, an open current period or a second current pointer. DUPLICATE for the same status on unchanged dates. CORRECT only for an explicit change inside one completed matching period. The application checks authorization separately. Return one label. /no_think"""
    for policy in ("binary", "segments"):
        os.environ["REVIEW_POLICY"] = policy
        replay = model.is_dir()
        os.environ["REVIEW_SOURCE"] = "replayed" if replay else "qwen3-0.6b"
        source = model / (policy + ".csv") if replay else model
        check(trial.trial(probe, folder / policy, source, policy == "binary", data))
