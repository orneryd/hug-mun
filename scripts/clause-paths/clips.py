"""Expose independent observations with source context. Never splice adjacent claims."""


def extend(intervals, a, b, cap):
    proposal = []
    for lo, hi in sorted([*intervals, (a, b)]):
        if proposal and proposal[-1][1] >= lo:
            proposal[-1] = (proposal[-1][0], max(hi, proposal[-1][1]))
        else:
            proposal.append((lo, hi))
    return proposal if sum(y - x for x, y in proposal) <= cap else intervals


def pack(text, ordered, cap=240, reserve=False):
    if cap <= 0:
        raise ValueError("nonpositive display cap")
    intervals = []
    clauses = []
    source = None
    for x in ordered:
        src, lo, hi, *_ = x
        if source is not None and source != src:
            raise ValueError("mixed reports")
        source = src
        a, b = x[8:10]
        if not (0 <= a <= lo < hi <= b <= len(text) and text[lo:hi] == x[10]):
            raise ValueError("invalid field provenance")
        if hi - lo > cap:
            continue
        if reserve:
            intervals = extend(intervals, lo, hi, cap)
        if b - a > cap:
            a = max(0, min(len(text) - cap, (lo + hi - cap) // 2))
            b = a + cap
        clauses.append((a, b))
    for a, b in clauses:
        intervals = extend(intervals, a, b, cap)
    return intervals


def visible(intervals, lo, hi):
    return any(a <= lo < hi <= b for a, b in intervals)


def field_page(text, ordered, disputes, cap=240):
    intervals = pack(text, ordered, cap, True)
    rows = []
    for x in ordered:
        src, lo, hi, unit, value, _, qualified, _, a, b, _ = x
        shown = visible(intervals, lo, hi)
        rows.append(
            {
                "source": src,
                "span": [lo, hi],
                "clause": [a, b],
                "unit": unit,
                "value": value if shown else None,
                "visible": shown,
                "context_missing": not visible(intervals, a, b),
                "qualified": bool(qualified),
                "missing_year": unit == "calendar" and value.startswith("?"),
                "status": "unverified",
            }
        )
    return {
        "rows": rows,
        "excerpts": [(a, b, text[a:b]) for a, b in intervals],
        "disputes": list(disputes),
        "decision": None,
    }
