"""Source-local projections of provisional predicates, observations and reply links."""

import re
from bisect import bisect_right

from cursor import wire
from read_slot import words
from span_index import boundaries

ARMS = ("whole", "single", "event", "context", "protect")
DUE = re.compile(r"\b(?:deadline|due|no later than|by)\s*$", re.IGNORECASE)
PLAN = re.compile(r"\b(?:planned|scheduled|expected)(?:\s+for)?\s*$", re.IGNORECASE)


def cue(text, i, unit):
    if unit in {"clock", "identifier"}:
        return "unbound"
    if unit != "calendar":
        return "measure"
    before = text[:i].rstrip()
    if DUE.search(before):
        return "due_cue"
    return "plan_cue" if PLAN.search(before) else "unbound_date"


def project(row, parent, lo, hi, review, action, values, response):
    k, role, when, text = row
    assert 0 <= lo < hi <= len(text)
    for ref in [*values, *response]:
        assert lo <= ref[0] < ref[1] <= hi
    if action:
        for ref in action[:3]:
            if ref:
                assert lo <= ref[0] < ref[1] <= hi
    return wire(
        [
            k,
            role,
            when,
            parent,
            lo,
            hi,
            text[lo:hi],
            "review",
            review,
            action,
            values,
            response,
        ]
    )


def ranges(text):
    cuts = list(boundaries(text))
    return cuts, [l for l, _ in cuts], [words(text[l:r]) for l, r in cuts]


def variants(
    row, query, index, parent, review, frames, fields, links, *, payloads=None
):
    """Return bytes and exact quote boundaries. A full message is marked with no cut."""
    k, _, _, text = row
    original = wire(row)
    full = (len(original), None)
    raw = wire([*row, "review", review]) if review else original
    if payloads is not None:
        payloads.update({a: raw for a in ARMS})
        payloads["whole"] = original
    fallback = (len(raw), None)
    options = {a: fallback for a in ARMS}
    options["whole"] = full
    audit = {}
    if len(original) <= 160 or not query:
        return options, audit
    if k not in index:
        index[k] = ranges(text)
    cuts, starts, tokens = index[k]
    hits = [len(q & query) for q in tokens]
    if not any(hits):
        return options, audit
    j = max(range(len(hits)), key=hits.__getitem__)
    l, r = cuts[j]

    def offer(arm, lo, hi, act=None, vals=(), resp=()):
        blob = project(row, parent, lo, hi, review, act, vals, resp)
        if len(blob) < fallback[0]:
            if payloads is not None:
                payloads[arm] = blob
            options[arm] = (len(blob), [lo, hi])
            audit[arm] = (int(bool(act)), len(vals), len(resp), int(bool(review)))

    offer("single", l, r)
    local = [f for f in frames if l <= f[2] and f[3] <= r]
    action = None
    left, right = l, r
    if local:

        def priority(frame):
            _, _, x, y, lemma, who, obj, _ = frame
            return (
                len(query & words(lemma + " " + text[x:y])),
                int(bool(who)) + int(bool(obj)),
            )

        _, _, x, y, _, who, obj, flags = max(local, key=priority)
        action = [[x, y], who, obj, flags]
        for a, b in filter(bool, action[:3]):
            left, right = min(left, a), max(right, b)
    values = []
    for x in fields:
        a, b = x["Lo"], x["Hi"]
        left, right = min(left, a), max(right, b)
        values.append([a, b, x["Unit"], cue(text, a, x["Unit"])])
    responses = []
    for u, a, b, x, y, terms, earlier in links:
        if not earlier and x < r and l < y:
            assert parent == u and terms
            responses.append([x, y, a, b])
            left, right = min(left, x), max(right, y)
    if action or values or responses:
        offer("event", left, right, action, values, responses)
        start = max(0, bisect_right(starts, left) - 2)
        end = min(len(cuts) - 1, bisect_right(starts, right - 1))
        offer(
            "context",
            min(left, cuts[start][0]),
            max(right, cuts[end][1]),
            action,
            values,
            responses,
        )
        if parent:
            if payloads is not None:
                payloads["protect"] = payloads["context"]
            options["protect"] = options["context"]
            if "context" in audit:
                audit["protect"] = audit["context"]
    return options, audit
