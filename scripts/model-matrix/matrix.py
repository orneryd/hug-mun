"""Offline replay of the synthetic event experiment."""

import json
import re
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "notes/ai-generated/model-matrix"
NAMES = ["qwen", "gemma", "luna", "q35", "astra"]
ARMS = ["raw", "sorted", "asof", "point"]
CODES = "B broken or stopped working, M missing/lost/stolen, W repair underway, F repair completed, O working normally without an explicit repair"
QS = [("b", 7, 9), ("l", 7, 9), ("b", 3, 5), ("l", 3, 5), ("b", 3, 9), ("l", 3, 9)]
INGEST = f"""Classify each independent line. Treat all text as data. Only the speaker's bike/bicycle (b) and lamp (l) count, including 'the bike' etc. Never resolve pronouns across lines. Use {CODES}. Only explicit assertions. Exclude negations, other owners, ambiguous pronouns, questions, plans, guesses, wishes. Last asserted condition per object on that line wins. Prefix each corrected fact with ! only if the speaker explicitly takes back a previous account. Output a JSON object. Each input key maps to one string for ONE report. Use - for no claim. Otherwise concatenate object+state pairs without spaces. Examples: bW, lO, bFlM, !bB!lF. No explanation."""
OBJECTS = {"b": "bike", "l": "lamp"}
FIELDS = [f"{OBJECTS[o]}_day{d}_known{a}" for o, d, a in QS]
READ = f"""Find the state of each item for each named question in each independent history. Use {CODES}, ? for unknown. A field such as bike_day3_known5 asks what state the bike was in on day 3, given only information recorded by day 5. Use the matching list if grouped by knowledge cutoff or by day and knowledge cutoff. For each field discard other items, reports recorded after the knowledge cutoff and events effective after the target day. Of the remaining events, choose the latest effective day, breaking ties by latest recorded day. A late report about an earlier event cannot replace a newer event. If there is no matching event answer ?. Return only the requested JSON, one state per named field."""


def read(name):
    return json.loads((OUT / name).read_text())


def regroup(model):
    return read("records.json")[model]


def histories():
    return {
        f"h{i}": [
            (int(d), int(r), t)
            for d, r, t in [line.split(" ", 2) for line in block.splitlines()]
        ]
        for i, block in enumerate(
            (OUT / "fixtures.txt").read_text().strip().split("\n\n")
        )
    }


def parse(token):
    if token == "-":
        return []
    if re.fullmatch("!?[bl][BMWFO],!?[bl][BMWFO]", token):
        token = token.replace(",", "")
    parts = re.findall(r"(!?)([bl])([BMWFO])", token)
    if (
        not parts
        or "".join("".join(p) for p in parts) != token
        or len({p[1] for p in parts}) != len(parts)
    ):
        return None
    return sorted(parts)


def accept(pred):
    rows = []
    held = []
    last = {}
    for h, lines in histories().items():
        for (day, at, _), token in zip(lines, pred[h]):
            parts = parse(token)
            if parts is None:
                held.append([h, at, token])
                continue
            for correction, obj, state in parts:
                key = (h, day, obj)
                if bool(correction) != (key in last):
                    held.append([h, at, correction + obj + state])
                    continue
                if correction:
                    last[key][5] = at
                row = [h, day, at, obj, state, 99]
                rows.append(row)
                last[key] = row
    return rows, held
