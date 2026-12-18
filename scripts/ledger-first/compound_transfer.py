"""Post-selection transfer checks. These extra sentences never enter the native index."""

import sys
from collections import Counter
from datetime import date
from pathlib import Path

from assertion_trial import read_index
from clauses import LIMIT, csv_rows
from compound_actions import JOIN, check, parse_parts, resolve
from measure import save
from reader import digest


def run(prior, notes):
    nodes = {
        x["key"]: x
        for inv in csv_rows(prior / "inventory.csv")
        for group in read_index(prior, inv).values()
        for x in group
    }
    rows = []
    tests = []
    for r in csv_rows(notes.parent / "temporal-provenance/speaker-selected.csv"):
        x = nodes[r["key"]]
        for variant, lead in [
            ("original", ""),
            ("same", "and "),
            ("changed", "and Nora "),
        ]:
            text = x["quote"]
            if lead:
                text = (
                    text.rstrip(".! ")
                    + " "
                    + lead
                    + "photographed a reference card on April 7, 2025."
                )
            assert len(text) <= LIMIT
            parts = parse_parts(x["scope"], x["turn"], text, 0, len(text))
            for inherit in (False, True):
                events, _, cases = resolve(parts, inherit)
                tests.extend(cases)
                last = (
                    events[-1]
                    if events and events[-1]["verb"] == "photographed"
                    else None
                )
                want = [x["actor"]] if variant == "same" else ["nora"]
                rows.append(
                    {
                        "name": r["name"],
                        "side": r["side"],
                        "variant": variant,
                        "arm": "inherit" if inherit else "explicit",
                        "hash": digest(text),
                        "chars": len(text),
                        "cue": int(bool(JOIN.search(text))),
                        "parts": len(parts),
                        "actions": len(events),
                        "detected": int(last is not None),
                        "actor": int(bool(last and last["actor"]["names"] == want))
                        if lead
                        else "",
                        "dated": int(
                            bool(last and last["day"] == date(2025, 4, 7).toordinal())
                        )
                        if lead
                        else "",
                    }
                )
    check(tests)
    save(notes / "transfer.csv", rows)
    print(
        "transfer",
        len(tests),
        Counter((r["variant"], r["arm"], r["actor"], r["dated"]) for r in rows),
    )
    print(
        "original",
        Counter(
            (r["cue"], r["parts"])
            for r in rows
            if r["variant"] == "original" and r["arm"] == "inherit"
        ),
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
