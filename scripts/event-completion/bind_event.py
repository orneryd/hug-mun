"""A frame is an addressable lead. None of these gates promotes a fact."""

import re
from collections import defaultdict

from contribution import OUT, REV
from schedule_reads import BITS, measure_field

AMBIG = {
    "it",
    "he",
    "she",
    "they",
    "him",
    "her",
    "them",
    "this",
    "that",
    "those",
    "these",
    "someone",
    "something",
    "one",
    "there",
    "which",
    "who",
    "what",
    "you",
}
CONSTRAINT = re.compile(
    r"\b(?:by|due|until|before|after|scheduled|expected|deadline|within|reported|wrote|said)\b",
    re.IGNORECASE,
)
ARMS = ("fields", "verb", "bound", "cursor", "clear")


def role_match(asked, seen):
    if not asked:
        return "yes"
    if not seen or asked in AMBIG or seen in AMBIG:
        return "open"
    return "yes" if asked == seen else "different"


def candidate(text, frame, plan, goal, values, others):
    verb, actor, obj = plan
    lo, hi, a, b, lemma, who, what, flags = frame
    assert lemma.casefold() == verb and 0 <= lo <= a < b <= hi <= len(text)

    def read(span):
        return (
            text[slice(*span)].casefold()
            if span and lo <= span[0] < span[1] <= hi
            else ""
        )

    x, y = read(who), read(what)
    roles = [role_match(actor, x), role_match(obj, y)]
    if "different" in roles:
        return None
    blocked = set(flags) & {"question", "modal_cue", "negative_cue"}
    seen = BITS["action"]
    for k, v in (("actor", x), ("object", y)):
        if v and v not in AMBIG:
            seen |= BITS[k]
    surface = text[a:b].casefold()
    if surface in OUT:
        seen |= BITS["outcome"]
    if surface in REV or lemma in {
        "revise",
        "correct",
        "change",
        "update",
        "reschedule",
    }:
        seen |= BITS["revision"]
    details = defaultdict(set)
    for start, end, unit, val, qual in values:
        if not lo <= start < end <= hi or qual:
            continue
        bits, full = measure_field(unit, val)
        if not full or not bits & goal:
            continue
        if bits & BITS["date"] and CONSTRAINT.search(text[lo:start]):
            continue
        if any(v[2] != a and v[0] <= start < end <= v[1] for v in others):
            continue
        seen |= bits
        details[unit].add(str(val))
    # A single frame must satisfy every requested role. No borrowing.
    anchored = bool(actor or obj)
    ok = anchored and "open" not in roles and not blocked and (seen & goal) == goal
    sig = (x, verb, y, tuple((k, tuple(sorted(v))) for k, v in sorted(details.items())))
    return (
        bool(ok),
        sig,
        bool(blocked or "open" in roles or any(len(v) > 1 for v in details.values())),
    )


def checkpoints(first, plans, goal, stream, docs, frames, values, at, alerts):
    result = dict.fromkeys(ARMS, 0)
    result["fields"] = first
    if len(plans) != 1:
        return result, set(), "multiple_actions" if plans else "no_action"
    plan = plans[0]
    verb = plan[0]
    members = set()
    candidates = []
    verbs = []
    issues = set()
    for k in stream.get(verb, ()):
        rows = frames[k]
        for f in rows:
            if f[4].casefold() != verb:
                continue
            if not set(f[7]) & {"question", "modal_cue", "negative_cue"} and at[k]:
                verbs.append(at[k])
            item = candidate(docs[k]["content"], f, plan, goal, values.get(k, ()), rows)
            if item is None:
                continue
            members.add(k)
            ok, sig, risk = item
            if k in alerts:
                issues.add("review")
            if risk:
                issues.add("uncertain")
            if ok:
                candidates.append((k, sig))
    if not first:
        return result, members, "fields_open"
    if not verbs:
        return result, members, "no_visible_verb"
    result["verb"] = max(first, min(verbs))
    usable = [at[k] for k, _ in candidates if at[k]]
    if not usable:
        return result, members, "no_bound_frame"
    result["bound"] = max(first, min(usable))
    if any(not at[k] for k in members):
        return result, members, "outside_pool"
    result["cursor"] = max(first, max(at[k] for k in members))
    if len({sig for _, sig in candidates}) != 1:
        issues.add("competing")
    if issues:
        return result, members, "+".join(sorted(issues))
    result["clear"] = result["cursor"]
    return result, members, "clear"
