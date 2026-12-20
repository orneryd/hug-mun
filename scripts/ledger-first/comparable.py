"""Convert Luna pointers into provisional, role-specific evidence."""

import json
import re
from collections import Counter

from clauses import csv_rows
from comparable_luna import FIELDS, jobs, packet, validate
from contradiction import NUM, OBJECT, OMIT, VENUE, canon
from fields_ingest import stem
from leads_luna import identity
from neighbor_trial import proof
from reader import digest
from whole_question import PRONOUNS

ROLES = ("theme", "person", "place", "identifier", "order", "actor")
STOP = (
    OMIT
    | PRONOUNS
    | {
        "their",
        "mine",
        "yours",
        "us",
        "his",
        "these",
        "those",
        "she",
        "him",
        "myself",
        "itself",
        "ourselves",
        "someone",
        "something",
        "that",
        "this",
        "was",
        "were",
        "will",
        "may",
        "would",
        "could",
        "did",
        "been",
        "being",
        "do",
        "does",
        "had",
        "get",
        "of",
        "by",
        "for",
        "from",
        "to",
        "into",
        "out",
        "only",
        "about",
        "day",
        "days",
        "time",
        "weeks",
        "week",
        "month",
        "months",
        "year",
        "years",
        "first",
        "second",
        "third",
        "last",
        "next",
        "date",
        "event",
        "thing",
        "activity",
        "task",
        "target",
        "other",
    }
)
EMPTY = {"action": False, "fields": []}


def archive(s, notes, path):
    rows = {r["request"]: r for r in csv_rows(path)}
    seen = {}
    for p, words in jobs(s, notes):
        key = (p, digest(words))
        if key in seen:
            continue
        h = identity(packet(p, words))
        r = rows.pop(h)
        assert key == (r["panel"], r["tokens"])
        obj = json.loads(r["code"])
        seen[key] = validate(p, words, obj) if obj else {}
    assert not rows and Counter(p for p, _ in seen) == {
        "source": 2414,
        "question": 200,
        "fiction": 20,
    }
    return seen


def literal(words, code, key):
    indexes = code.get(key, [])
    if sorted(set(indexes)) != indexes:
        return []
    return [words[i - 1].casefold() for i in indexes]


def signature(words, code):
    values = {k: literal(words, code, k) for k in FIELDS}
    acts = values["action"]
    action = canon(acts[0]) if acts else ""
    result = {"action": action}
    for key in ROLES:
        phrase = values[key]
        if key == "order":
            v = NUM.get(phrase[0]) if phrase else None
            result[key] = {v} if v else set()
        elif key == "identifier":
            result[key] = (
                {tuple(phrase)}
                if len(phrase) == 2
                and phrase[0].isalpha()
                and re.fullmatch(r"[a-z]*\d+[a-z0-9]*", phrase[1])
                else set()
            )
        else:
            result[key] = {
                stem(OBJECT.get(t, VENUE.get(t, t)))
                for t in phrase
                if t.isalpha() and t not in STOP and len(t) > 1 and canon(t) != action
            }
    result["venue"] = {VENUE[t] for t in values["place"] if t in VENUE}
    return result


def compare(q, s):
    fields = []
    for idx, key in enumerate(ROLES, 1):
        x, y = q[key], s[key]
        if not x or not y:
            continue
        if key == "identifier" and next(iter(x))[0] != next(iter(y))[0]:
            continue
        exclusive = key in ("order", "identifier")
        if key == "place":
            a, b = q["venue"], s["venue"]
            exclusive = len(a) == len(b) == 1 and a != b
        fields.append(
            {
                "role": idx,
                "present": True,
                "overlap": bool(x & y),
                "exclusive": exclusive,
            }
        )
    return {
        "action": bool(q["action"] and q["action"] == s["action"]),
        "fields": fields,
    }


def conflict(f):
    return 3 <= f["role"] <= 5 and f["present"] and not f["overlap"] and f["exclusive"]


def veto(e):
    return e["action"] and any(map(conflict, e["fields"]))


def supports(e):
    return (
        e["action"]
        and not veto(e)
        and any(
            1 <= f["role"] <= 4 and f["present"] and f["overlap"] for f in e["fields"]
        )
    )


def details(e):
    return {
        "action": int(e["action"]),
        "comparable": " ".join(
            ROLES[f["role"] - 1] for f in e["fields"] if f["present"]
        ),
        "agree": " ".join(ROLES[f["role"] - 1] for f in e["fields"] if f["overlap"]),
        "veto": int(veto(e)),
        "support": int(supports(e)),
    }


def pool(r):
    return [
        uid
        for uid, e in r["options"]
        if uid not in (0, r["old"], r["other"]) and supports(e)
    ]


def choose(r):
    if r["locked"] or not (veto(r["current"]) if r["old"] else r["fill"]):
        return r["old"]
    kept = pool(r)
    return kept[0] if len(kept) == 1 else 0


def joint(pair):
    x, y = map(choose, pair)
    return [
        v if x != y or v == r["old"] else 0 for v, r in zip((x, y), pair, strict=True)
    ]


def corroborate(x, y):
    return x if x == y else 0


def verify(pairs, leads, symbols):
    for i in range(0, max(len(pairs), len(leads), len(symbols)), 1500):
        a, b, c = [xs[i : i + 1500] for xs in (pairs, leads, symbols)]
        result = proof("Comparable", {"pairs": a, "leads": b, "symbols": c})
        assert result == [
            list(map(joint, a)),
            [[supports(e), veto(e)] for e in b],
            [corroborate(*v) for v in c],
        ]
    print(
        len(pairs),
        "pairs",
        len(leads),
        "field comparisons",
        len(symbols),
        "symbols matched Lean",
        flush=True,
    )
