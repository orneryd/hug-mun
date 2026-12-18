"""Diagnostic abstention flag. No change to the retrieval index or scores."""

import re
import sys
from collections import Counter
from pathlib import Path

from clauses import csv_rows
from compound_actions import parse_parts, resolve
from measure import save, sha
from reader import digest, load

ANCHOR = re.compile(
    r"^(?:a|an|the|some|my|our|his|her|their|this|these|those|that|it|them|us|me|you|on|at|in|from|up|down|for|to|out|by|with|into|back|off|over|through|after|before)\b",
    re.IGNORECASE,
)


def flag(text, x):
    rest = text[x["lo"] + len(x["verb"]) : x["hi"]].strip()
    return bool(
        x["inherited"]
        and x["verb"].endswith("ed")
        and re.match("[a-z]", rest)
        and not ANCHOR.match(rest)
    )


def run(f, prior, lab, notes):
    rows = []
    samples = [
        "I ordered soup and grilled cheese.",
        "I paid for bread and baked beans.",
        "I collected tickets and checked bags.",
        "I opened the shop and sold bread.",
    ]
    for source, examples in [
        ("challenge", samples),
        ("control", load(notes / "inputs.json")),
    ]:
        for j, text in enumerate(examples, 1):
            events = resolve(parse_parts(source, 1, text, 0, len(text)), True)[0]
            for x in events:
                if x["inherited"]:
                    rows.append(
                        {
                            "source": source,
                            "case": j,
                            "seq": x["seq"],
                            "review": int(flag(text, x)),
                        }
                    )
    save(notes / "modifiers.csv", rows)
    inv = {r["scope"]: r for r in csv_rows(prior / "inventory.csv")}
    visible = {
        r["key"]
        for r in csv_rows(notes / "revised/projection.csv")
        if r["arm"] == "replace" and r["implicit"] == "1" and r["added"] == "1"
    }
    counts = Counter()
    for row in csv_rows(notes / "revised/inventory.csv"):
        scope = row["scope"]
        src = f / "inputs" / (scope + ".json")
        store = lab / "actions" / src.name
        assert sha(src) == inv[scope]["input"] and sha(store) == row["sha"]
        data = load(store)
        raw = dict(load(src))
        dated = {x["key"] for x in data["candidates"] if x["inherited"]}
        for g in data["ledger"]:
            t = g["turn"]
            text = raw[t]
            for x in g["events"]:
                if x["inherited"]:
                    a, b = x["begin"], x["hi"]
                    key = digest([scope, t, a, b, text[a:b]])
                    for name, include in [
                        ("all", True),
                        ("dated", key in dated),
                        ("visible", key in visible),
                    ]:
                        if include:
                            counts[name, flag(text, x)] += 1
    summary = [
        {"set": k, "n": counts[k, True] + counts[k, False], "review": counts[k, True]}
        for k in ("all", "dated", "visible")
    ]
    save(notes / "modifier-counts.csv", summary)
    print(summary, [(r["source"], r["case"]) for r in rows if r["review"]])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
