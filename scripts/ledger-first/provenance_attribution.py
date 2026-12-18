"""Synthetic coreference intervention. No rewrite is applied to native scoring."""

import re
import sys
from collections import Counter
from itertools import product
from pathlib import Path

from assertion_trial import read_index
from clauses import LIMIT, csv_rows
from measure import save
from provenance import SINGULAR, Ledger, check
from reader import digest


def participant(text):
    text = re.sub(r"\bI['’]ve\b", "Riley has", text)
    text = re.sub(r"\bI['’]m\b", "Riley is", text)
    return SINGULAR.sub(
        lambda m: "Riley's" if m[0].lower() in {"mine", "my"} else "Riley", text
    )


def probe(text, mode, condition):
    author = "Jon" if condition == "wrong" else "Mara"
    first = f"Mara saw that {text}."
    messages = [first] * (2 if condition == "ambiguous" else 1)
    messages.append(
        f"{author} said, “{text}.”"
        if mode == "quotation"
        else f"Jon summarized {author}'s report: {text}."
    )
    messages.append(f"Mara retracts her observation that {text}.")
    chars = len("\n".join(messages))
    assert chars <= LIMIT
    g = Ledger("example", True)
    events = [g.add(x) for x in messages]
    original = events[0]
    derived = events[-2]
    assert not derived["created"] and not derived["independent"]
    assert g.surviving(original) != "keep"
    return {
        "mode": mode,
        "condition": condition,
        "chars": chars,
        "linked": int(bool(derived["parent"])),
        "exact": int(derived["parent"] == original["uid"]),
        "expected": int(condition == "unique"),
        "status": g.surviving(original),
    }, g.cases


def run(prior, notes):
    inputs = {
        x["key"]: x["quote"]
        for inv in csv_rows(prior / "inventory.csv")
        for group in read_index(prior, inv).values()
        for x in group
    }
    rows, tests = [], []
    for r in csv_rows(notes / "selected.csv"):
        text = participant(inputs[r["key"]])
        for mode, condition in product(
            ("quotation", "summary"), ("unique", "wrong", "ambiguous")
        ):
            obs, ts = probe(text, mode, condition)
            rows.append(
                {"name": r["name"], "side": r["side"], "digest": digest(text), **obs}
            )
            tests.extend(ts)
    check(tests)
    save(notes / "attribution.csv", rows)
    print(
        len(tests),
        "checked",
        Counter((r["mode"], r["condition"], r["linked"], r["exact"]) for r in rows),
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
