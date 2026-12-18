"""Controlled same-subject collisions, independent of BEAM scoring."""

import sys
from datetime import date, timedelta
from pathlib import Path

from history_controls import check
from history_records import Timeline
from measure import save


def report(d):
    return f"I rated my room temperature as fair on {d}."


def run(notes):
    rows = []
    trials = []
    readings = []
    for i in range(100):
        t = Timeline(str(i))
        first = date(2024, 1, 1) + timedelta(days=i)
        days = [(first + timedelta(days=j)).isoformat() for j in range(250)]
        pos = (i * 97) % 249
        for turn, d in enumerate(days, 1):
            t.report(turn, report(d))
        assert len(t.ledger) == 250
        k = list(t.ledger)[pos]
        obj = t.ledger[k]["key"]
        valid = t.ledger[k]["day"]
        last = first.toordinal() + 249
        base = report(days[pos])
        for j, (a, b) in enumerate(
            [
                ("I rated", "We rated"),
                ("my", "our"),
                ("rated", "recorded"),
                ("room", "water"),
            ],
            251,
        ):
            t.report(j, base.replace(a, b))
        assert len(t.ledger) == 254
        change = (
            f"Correction: I rated my room temperature as low on {days[pos]}, not fair."
        )
        t.report(255, change)
        t.report(256, change.replace("low", "high"))
        t.report(257, base)
        t.report(258, change.replace("low", "high").replace("not fair", "not low"))
        assert len(t.events) == 3
        exact = [e["CORRECTS"] for e in t.events] == [k, None, None]
        before = t.state(obj, valid, 254)
        after = t.state(obj, valid, 255)
        current = t.state(obj, last, 258)
        ambiguous = t.state(obj, valid, 258)
        stable = t.read(k, 258)["value"] == "low"
        ok = (
            exact
            and before == "fair"
            and after == "low"
            and current == "fair"
            and ambiguous is None
            and stable
        )
        evidence = "\n".join(
            [base, report(days[-1]), base] + [e["source"] for e in t.events]
        )
        assert len(evidence) <= 16000
        rows.append(
            {
                "history": i,
                "position": pos + 1,
                "reports": 258,
                "exact": int(exact),
                "prior": before,
                "after": after,
                "latest": current,
                "ambiguous": int(ambiguous is None),
                "preserved": int(stable),
                "chars": len(evidence),
                "correct": int(ok),
            }
        )
        trials.extend(t.trials)
        readings.append(t.ledger[k]["case"])
    check(trials, readings)
    save(notes / "stress.csv", rows)
    print("passed", sum(r["correct"] for r in rows), "/", len(rows))


if __name__ == "__main__":
    run(Path(sys.argv[1]))
