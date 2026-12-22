"""Role reads on explicitly scoped events. A lexical hit alone is insufficient."""

from collections import defaultdict

from index_events import materialize


def decide(witnesses, complete):
    values = defaultdict(set)
    for value, address in witnesses:
        values[value].add(address)
    state = (
        "conflict"
        if len(values) > 1
        else "supported"
        if complete and values
        else "unknown"
    )
    return {
        "state": state,
        "evidence": {v: sorted(a) for v, a in sorted(values.items())},
    }


def read(case, mentions, mode):
    query = mentions[case["focus"]]
    missing = {(q.verb, f) for q in query for f in q.refs}
    rows = [
        r
        for r in case["rows"]
        if r["time"] < case["time"]
        and (mode == "unscoped" or r["event"] == case["event"])
    ]
    if mode == "none":
        rows = []
    if mode == "latest":
        rows = sorted(rows, key=lambda r: r["time"])[-1:]
    result = {}
    for verb, field in sorted(missing):
        claims = []
        for r in rows:
            for m in mentions[r["unit"]]:
                if m.verb == verb and not m.flags and getattr(m, field):
                    claims.append((getattr(m, field), r["key"]))
        result[field] = decide(claims, case["complete"] and mode != "none")
    return result


def extract(text, frames):
    return [materialize("source", text, f) for f in frames]
