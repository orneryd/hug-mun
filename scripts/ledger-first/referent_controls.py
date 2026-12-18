"""Run the published synthetic controls separately from the conversation study."""

import sys
from pathlib import Path

from assertion_ledger import collect
from fields_ingest import import_scope
from measure import save
from neighbor_trial import proof
from reader import load
from referent_ingest import answers, history, ingest


def fixture(script):
    raw = dict(enumerate(script.split("|"), 1))
    indexed = collect("fixture", raw, list(import_scope("fixture", raw.items())))[0]
    return ingest("fixture", raw, indexed)


def run(notes):
    samples = []
    cases = []
    for name, script, expected, *final in load(notes / "controls.json"):
        ledger, events = fixture(script)
        assert ledger, name
        key = next(iter(ledger))
        case = ledger[key]["case"]
        cases.extend(x["case"] for x in ledger.values())
        first = history(ledger, events, key, case["tick"])["value"]
        end = history(ledger, events, key, len(script.split("|")))
        want = final[0] if final else expected
        samples.append(
            {
                "name": name,
                "expected": expected,
                "before": first,
                "want_now": want,
                "now": end["value"],
                "reports": len(events),
                "changes": len(end["changes"]),
                "correct": int(first == expected and end["value"] == want),
            }
        )
    assert proof("Referents", cases) == [answers(t) for t in cases]
    save(notes / "controls.csv", samples)
    print(
        "controls",
        len(samples),
        "passed",
        sum(r["correct"] for r in samples),
        "records",
        len(cases),
    )
    for r in samples:
        if not r["correct"]:
            print(r)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
