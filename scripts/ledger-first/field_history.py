"""Immutable field reports. A slot requires an explicit event binding and track."""

import re
from collections import Counter
from itertools import chain

from fields_ingest import calendar_fields
from frame_infer import tokens
from reader import digest
from shared_frame import ROLES, SKIP, frame, normalized


def slot(scope, event, track, field):
    if not all((scope, event, field)) or track not in ("expected", "observed"):
        raise ValueError("missing binding")
    return {"scope": scope, "event": event, "track": track, "field": field}


def report(k, origin, tick, value, attested=True):
    return {
        "slot": k,
        "origin": origin,
        "tick": tick,
        "value": value,
        "attested": attested,
    }


def read(slot, cut, log):
    rows = [
        r
        for r in log
        if r["slot"] == slot and r["attested"] and r["origin"] and r["tick"] <= cut
    ]
    live = [
        r
        for r in rows
        if r["value"]
        and not any(s["origin"] == r["origin"] and s["tick"] > r["tick"] for s in rows)
    ]
    if not live:
        return ["unknown", ""]
    if len({r["value"] for r in live}) > 1:
        return ["conflict", ""]
    return [
        "verified" if len({r["origin"] for r in live}) > 1 else "stated",
        live[0]["value"],
    ]


def parse(scope, text, code, source=None):
    """Keep the anchored core. Discard malformed or overlapping optional groups separately."""
    parts = code.split("|")
    if len(parts) != 7 or parts[0] != "D":
        return None
    # The action clause itself must be direct. Only its date can come from a neighbor.
    if source and source["method"] not in ("direct", "neighbor"):
        return None
    anchor = source | {"method": "direct"} if source else None
    core, _ = frame(scope, text, "|".join(parts[:3] + ["0"] * 4), source=anchor)
    if not core:
        return None
    words = tokens(text)
    heads = set(map(int, parts[1:3]))
    groups = {}
    for role, group in zip(ROLES, parts[3:], strict=True):
        if re.fullmatch(r"[1-9]\d{0,2}(?:,[1-9]\d{0,2}){0,9}", group):
            indexes = list(map(int, group.split(",")))
            if max(indexes) <= len(words) and not heads.intersection(indexes):
                groups[role] = indexes
    counts = Counter(chain.from_iterable(groups.values()))
    for role, indexes in groups.items():
        if all(counts[i] == 1 for i in indexes):
            core[role] = sorted(
                {
                    normalized(words[i - 1])
                    for i in indexes
                    if words[i - 1].lower() not in SKIP
                }
            )
    core["content"] = terms(text, heads)
    return core


def terms(text, exclude=()):
    return sorted(
        {
            normalized(w)
            for i, w in enumerate(tokens(text), 1)
            if i not in exclude and w.lower() not in SKIP
        }
    )


def stream(x, core):
    """Emit claims at the actual supporting span. No report timestamp supplies a date."""
    rows = []
    origin = digest([x["scope"], x["turn"]])
    for tick, (key, text) in enumerate(x["sources"], 1):

        def add(field, value, attested=True, tick=tick):
            k = slot(x["scope"], x["key"], "observed", field)
            rows.append(report(k, origin, tick, str(value), attested))

        if key == x["key"]:
            assert text == x["quote"]
            for field in ("subject", "verb", "status"):
                add(field, core[field])
            for role in ROLES:
                if core[role]:
                    add(role, " ".join(core[role]), False)
        if key != x["key"] or x["method"] == "direct":
            raw = calendar_fields(text)
            for field in ("month", "day", "year"):
                if x[field] and raw[field] == x[field]:
                    add(field, x[field])
    return rows


def snapshot(x, core, rows, cut, tests, counts):
    record = core.copy()
    for name in ("subject", "verb", "status", "month", "day", "year", *ROLES):
        k = slot(x["scope"], x["key"], "observed", name)
        case = {"slot": k, "cut": cut, "log": [r for r in rows if r["slot"] == k]}
        tests.append(case)
        state, v = read(**case)
        counts[name, state] += 1
        if name not in ROLES:
            record[name] = v
        else:
            record[name] = sorted(
                {w for r in case["log"] if r["tick"] <= cut for w in r["value"].split()}
            )
    if not all(record[k] for k in ("subject", "verb", "status")):
        return None
    visible = [t for _, t in x["sources"][:cut]]
    extra = " ".join(t for t in visible if t != x["quote"])
    record["content"] = sorted(set(core["content"] + terms(extra)))
    record["numbers"] = sorted(
        {w for t in visible for w in tokens(t) if w[0].isdigit()}
    )
    return record | {"uid": x["key"], "turn": x["turn"], "quotes": visible}


def matches(q, *rows):
    if not q["content"] or not set(q["content"]) <= set().union(
        *(r["content"] for r in rows)
    ):
        return False
    if not set(q["numbers"]) <= set().union(*(r["numbers"] for r in rows)):
        return False
    return not any(
        set(q[a]).intersection(r[b])
        for r in rows
        for a in ROLES
        for b in ROLES
        if a != b
    )


MONTHS = {
    normalized(w)
    for w in [
        "January",
        "February",
        "March",
        "April",
        "May",
        "June",
        "July",
        "August",
        "September",
        "October",
        "November",
        "December",
        "Jan",
        "Feb",
        "Mar",
        "Apr",
        "Jun",
        "Jul",
        "Aug",
        "Sep",
        "Sept",
        "Oct",
        "Nov",
        "Dec",
    ]
}


def linked(a, b):
    if a["turn"] <= b["turn"] or not a["day"] or not a["month"]:
        return False
    if any(
        a[k] != b[k] for k in ("scope", "subject", "verb", "status", "day", "month")
    ):
        return False
    if a["year"] and b["year"] and a["year"] != b["year"]:
        return False
    shared = (
        set(a["content"]).intersection(b["content"])
        - MONTHS
        - set(a["dates"])
        - set(b["dates"])
    )
    return any(w.isalpha() and len(w) > 1 for w in shared)


def companion(a, pool):
    options = [b for b in pool if linked(a, b)]
    return options[0] if len(options) == 1 else None
