"""Provisional event hints. No source field is rewritten or promoted to truth."""

import json
import re
from collections import defaultdict

from fields_ingest import calendar_fields
from reader import load

BOUND = re.compile(
    r"\b(?:must|due|deadline|by|before|after|until|since|within)\b", re.IGNORECASE
)


def event(entry):
    (agent, action, obj, mods, days, risk, owned), place, sole, sentence = entry
    date = calendar_fields(sentence)
    ambiguous = date["precision"] in {"invalid", "multiple"}
    bound = bool(BOUND.search(sentence))
    if not sole or ambiguous:
        when = [0, 0, 0, ""]
    else:
        when = [
            date["year"],
            date["month"],
            date["day"],
            days[0] if len(days) == 1 else "",
        ]
    return [
        agent,
        action,
        obj,
        mods,
        place,
        when,
        bool(risk or bound or ambiguous),
        owned,
    ]


def cache(out):
    with (out / "parsed.jsonl").open() as rows:
        return {
            s: ([], [event(e) for e in json.loads(row)])
            for s, row in zip(load(out / "texts.json"), rows, strict=True)
        }


def differs(x, y):
    return bool(x and y and x != y)


def agreement(q, f, same, checks):
    actor, verb, patient, mods, place, date, _, own = q
    who, action, obj, details, loc, when, blocked, owned = f
    scope = same or not (own or owned or "@speaker" in (actor, who, patient, obj))
    exact = bool(verb and verb == action)
    overlap = set(mods) & set(details)
    conflict = bool(
        differs(actor, who)
        or differs(patient, obj)
        or differs(place, loc)
        or (mods and details and not overlap)
        or any(differs(x, y) for x, y in zip(date, when, strict=True))
    )
    score = 0
    if patient and patient == obj:
        score += 1 + int(bool(overlap))
    if place and place == loc:
        score += 2
    if date[3] and date[3] == when[3]:
        score += 1
    if date[1] and date[2] and date[1:3] == when[1:3]:
        score += 1 + int(bool(date[0] and date[0] == when[0]))
    result = score if scope and exact and not (blocked or conflict) else 0
    checks.append(list(map(int, (scope, exact, blocked, conflict, score, result))))
    return result


def select(query, options, same, checks):
    values = [
        max(
            (
                agreement(q, f, same, checks)
                for q in query
                for f in frames
                if q[1] == f[1]
            ),
            default=0,
        )
        for frames in options
    ]
    best = max(values, default=0)
    return values.index(best) + 1 if best and values.count(best) == 1 else 0


def reorder(choices, rank):
    if not rank:
        return choices
    return [choices[rank - 1], *choices[: rank - 1], *choices[rank:]]


def pack(bank, choices, width, limit=16000):
    """Open selected assertions in rank rounds. A shared handle costs once."""
    seen = set()
    turns = set()
    packed = [[] for _ in choices]
    size = 0
    for k in range(3):
        for q, row in enumerate(choices):
            if k >= len(row):
                continue
            t, j = row[k]
            if (t, j) not in seen:
                lo, hi, raw = bank["u" + str(t)][j][:3]
                assert hi - lo == len(raw)
                cost = len(f"[u{t}@{lo}:{hi}] {raw}\n")
                if size + cost > limit or (t not in turns and len(turns) >= width):
                    continue
                size += cost
                turns.add(t)
                seen.add((t, j))
            packed[q].append([t, j])
    assert size <= limit and len(turns) <= width
    return packed, size, len(turns)


def chosen_material(bank, choices):
    selected = defaultdict(list)
    for t, j in sorted({tuple(x) for row in choices for x in row}):
        key = "u" + str(t)
        selected[key].append(bank[key][j][:3])
    return selected
