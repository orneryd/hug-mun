"""Single-reference attribution before traversing the report-date chain."""

import itertools
import re
from collections import defaultdict
from datetime import date

from attribute_gate import ID, RELATIVE
from clock_dates import MONTHS
from fields_ingest import calendar_fields, parse
from independent_search import terms
from joint_refs import ASK, UNSAFE
from premise_ingest import AMBIG, PRESENT

PLAN = re.compile(
    r"\b(?:plan\w*|deadline|due|target\w*|scheduled|expected|by)\b", re.IGNORECASE
)
IGNORED = set(
    terms(
        "many long much time days weeks months hours years date period first last final took happen since after before between when"
    )
)
INVALID = re.compile(
    r"\b(?:if|might|could|perhaps|possibly|hypothetical|allegedly|assuming|would|maybe|almost|nearly|probably)\b",
    re.IGNORECASE,
)

SPECIFIC = re.compile(
    r"\b(?:plan\w*|deadline|due|target\w*|scheduled|expected)\b", re.IGNORECASE
)
VALUE = re.compile(
    r"(?<!\w)([$£€]?)\s*(\d+(?:,\d{3})*(?:\.\d+)?)(?![\w])\s*(%|hours?|days?|weeks?|months?|years?|minutes?|dollars?|miles?|kilometers?|kg\b)?",
    re.IGNORECASE,
)


def literals(text):
    return {
        (m[1], m[2].replace(",", ""), (m[3] or "").lower().removesuffix("s"))
        for m in VALUE.finditer(text)
    }


def preserved(ref, text):
    def months(s):
        return {MONTHS[w] for w in re.findall("[a-z]+", s.casefold()) if w in MONTHS}

    return literals(ref) <= literals(text) and months(ref) <= months(text)


def keys(s):
    return {(m[1].lower(), m[2]) for m in ID.finditer(s)}


def features(s):
    return set(terms(s)) - IGNORED


def calendar(x):
    return (x["year"], x["month"], x["day"])


def day(x):
    return date(*calendar(x)).toordinal() if x["precision"] == "full" else 0


def record(x, text, strict=False):
    if (
        not x["safe"]
        or not x["day"]
        or not x["month"]
        or ASK.match(text)
        or UNSAFE.search(text)
        or INVALID.search(text)
        or RELATIVE.search(text)
        or AMBIG.search(text)
    ):
        return None
    planned = bool(x["plan"] or x["relation"] in ("by", "before") or PLAN.search(text))
    if strict:
        planned = bool(x["plan"] or SPECIFIC.search(text))
    occurred = bool(
        x["occurred"]
        and not planned
        and x["actor"]
        and x["action"] not in PRESENT
        and x["relation"] == "on"
    )
    if not occurred and not planned:
        return None
    return x | {
        "quote": text,
        "planned": planned,
        "occurred": occurred,
        "ordinal": day(x),
        "terms": features(text),
        "keys": keys(text),
    }


def ledger(scope, raw, rows, strict=False):
    index = defaultdict(list)
    days = set()
    for x in rows:
        if not x["day"]:
            continue
        assert x["scope"] == scope
        text = raw[x["turn"]][x["lo"] : x["hi"]]
        assert all(x[k] == v for k, v in calendar_fields(text).items())
        a = record(x, text, strict)
        if a:
            index[x["turn"]].append(a)
            if a["occurred"] and a["ordinal"]:
                days.add(a["ordinal"])
    ordered = sorted(days)
    return index, dict(itertools.pairwise(ordered))


def accepts(a):
    return bool(
        a["scope"]
        and a["turn"] > 0
        and a["hits"] >= 2
        and a["hits"] * 2 >= a["wanted"]
        and a["grounded"]
        and a["identity"]
        and a["compatible"]
        and not a["ambiguous"]
    )


def resolve(scope, ref, ranks, index, strict=False):
    wanted = features(ref)
    if strict:
        wanted = {w for w in wanted if not w.isdigit()}
    named = keys(ref)
    q = parse(ref)
    empty = {
        "scope": scope,
        "turn": 0,
        "ordinal": 0,
        "hits": 0,
        "wanted": len(wanted),
        "grounded": False,
        "identity": False,
        "compatible": False,
        "ambiguous": False,
        "occurred": False,
    }
    choices = []
    for i, t in enumerate(ranks):
        for a in index.get(t, []):
            shared = wanted & a["terms"]
            match = bool(
                named <= a["keys"]
                and (not q["actor"] or q["actor"] == a["actor"])
                and (not q["occurred"] or q["action"] == a["action"])
                and (not q["count"] or q["count"] == a["count"])
                and all(not q[k] or q[k] == a[k] for k in ("year", "month", "day"))
            )
            compatible = bool(a["planned"] == bool(PLAN.search(ref)) and q["safe"])
            if strict:
                match = match and preserved(ref, a["quote"])
                compatible = a["planned"] == bool(SPECIFIC.search(ref)) and q["safe"]
            if not (match and compatible and shared):
                continue
            score = sum(2 if len(w) >= 5 else 1 for w in shared)
            info = empty | {
                "turn": t,
                "ordinal": a["ordinal"],
                "hits": len(shared),
                "grounded": bool(a["quote"] and a["scope"] == scope and a["turn"] == t),
                "identity": match,
                "compatible": compatible,
                "occurred": a["occurred"],
            }
            choices.append((score, i, a, info))
    if not choices:
        return empty, None
    choices.sort(key=lambda v: (-v[0], v[1], v[2]["lo"]))
    score, _, a, info = choices[0]
    rival = any(
        v * 5 >= 4 * score and (calendar(x) != calendar(a) or x["actor"] != a["actor"])
        for v, _, x, _ in choices[1:]
    )
    return info | {"ambiguous": rival}, a


def follow(a, b, successors):
    if not (
        accepts(a)
        and accepts(b)
        and a["scope"] == b["scope"]
        and a["turn"] != b["turn"]
        and a["occurred"]
        and b["occurred"]
        and 0 < a["ordinal"] < b["ordinal"]
    ):
        return []
    path = []
    t = a["ordinal"]
    while t < b["ordinal"]:
        u = successors.get(t)
        if u is None or u <= t or u > b["ordinal"]:
            return []
        path.append({"scope": a["scope"], "src": t, "dst": u})
        t = u
    return path


def evaluate(a, b, path):
    left, right = accepts(a), accepts(b)
    ok = bool(
        left
        and right
        and a["scope"] == b["scope"]
        and a["turn"] != b["turn"]
        and a["occurred"]
        and b["occurred"]
        and 0 < a["ordinal"] < b["ordinal"]
    )
    t = a["ordinal"]
    for e in path:
        ok = ok and e["scope"] == a["scope"] and e["src"] == t and t < e["dst"]
        t = e["dst"]
    ok = ok and t == b["ordinal"]
    return [left, right, ok, sum(e["dst"] - e["src"] for e in path) if ok else None]
