"""Post hoc source-only binding of two delay constructions. No panel changes."""

import json
import re
import sys
from pathlib import Path

from measure import save
from quantity_ingest import mentions
from quantity_rules import NOUN, STOP, ask, decide, normalize
from quantity_trial import request, run_lean
from reader import digest, load

SUFFIX = re.compile(r" (?:of|to) (" + NOUN + r")(?=[.?!,;]| ->-> |$)", re.IGNORECASE)
OBJECT = re.compile(r"\bdelayed (" + NOUN + r") by $", re.IGNORECASE)


def bind(text, r):
    start = r["offset"]
    left = text[:start].lower()
    right = text[start + len(r["literal"]) :].lower()
    if (
        not r["days"]
        or STOP.search(left)
        or re.search(
            r"\b(correction|instead|possibly|or|never|not|cancelled|if)\b", right
        )
    ):
        return None
    matched = OBJECT.search(left)
    if right.startswith(" delay "):
        matched = SUFFIX.match(right[len(" delay") :])
    elif not re.match(r"^(?:[.?!,;]| ->-> |$)", right):
        return None
    if not matched:
        return None
    name = normalize(matched[1])
    if not name or re.search(r"\b(?:and|or|it|they|by|was|were)\b", name):
        return None
    return r | {
        "sourceRole": "L",
        "role": "L",
        "origin": name + "/planned",
        "target": name + "/actual",
    }


def prepare(base, folder):
    folder.mkdir(exist_ok=True)
    records = []
    typed = []
    for path in sorted((base / "inputs").glob("*-??.json")):
        for t, text in load(path):
            if "delay" not in text.lower():
                continue
            for r, _ in mentions(path.stem, t, text):
                x = bind(text, r)
                if x is None:
                    continue
                name = x["origin"].split("/")[0]
                # This generated question is an endpoint check, never a benchmark prompt.
                q = ask("How late was " + name + "?")
                typed.append(request(x, "source", q, t))
                typed.append(request(x, "source", ("gap", q[1], q[2]), t))
                records.append(
                    {
                        "scope": path.stem,
                        "turn": t,
                        "task": digest([path.stem, name]),
                        "days": r["days"],
                        "input": r["report"],
                    }
                )
    (folder / "matches.json").write_text(json.dumps(records))
    run_lean(folder, typed)


def audit(folder, notes):
    rows = load(folder / "matches.json")
    result = load(folder / "cypher.json")
    assert (
        result
        == load(folder / "lean.json")
        == list(map(decide, load(folder / "typed.json")))
    )
    assert len(rows) * 2 == len(result)
    for i, r in enumerate(rows):
        r["lateness"] = result[2 * i][1]
        r["elapsed"] = result[2 * i + 1][1]
        assert r["elapsed"] is None
    save(notes / "delay-check.csv", rows)


if __name__ == "__main__":
    base, lab, notes = map(Path, sys.argv[2:])
    if sys.argv[1] == "prepare":
        prepare(base, lab / "delays")
    else:
        audit(lab / "delays", notes)
