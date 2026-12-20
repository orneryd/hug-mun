"""Reopen provisional event choices without transferring verification."""

import re

from binding_rules import action, ordinal, participant, query
from fact_times import DUE, OCCURRED, SCHEDULED
from independent_gate import features
from neighbor_trial import proof
from qualified_rules import matches
from speech_roles import parts

BLOCK = r"\b(?:not|never|cancelled|canceled|incorrect|wrong|mistaken|hypothetically|maybe|allegedly|reportedly|might|would|could|heard|quoted)\b|n['’]t\b"
FUTURE = r"\b(?:planning|planned|want|hope|trying|going|expect|intend|need) to\b|\b(?:upcoming|will|scheduled|due|deadline|pending)\b"
STOP = set(
    features(
        "about just have really already been need want make getting finally successfully going plan planned ever time next last days year other target"
    )
)


def describe(ws, r):
    reading = query(ws, r, True)
    if not reading:
        return None
    fields, tokens = reading
    content = tokens - STOP - {fields["verb"], fields["who"]}
    return fields, content


def strength(w, scope, request, ask):
    """A lead can lack a year. Its score is never a calendar value."""
    if not request:
        return 0, 0
    fields, obj = request
    span, _, _, condition, question = parts(" ".join(w.words))
    if "OTHER" in span or re.search(BLOCK, span, re.IGNORECASE):
        return 0, 0
    words = span.split()
    at = words.index("TARGET")
    near = words[max(0, at - 20) : at + 10]
    before = " ".join(words[:at]).lower()
    requested = fields["kind"]
    role = w.src["role"]
    if not role:
        if re.search(r"\b(?:due|deadline|by)\s*$", before):
            role = DUE
        elif re.search(r"\b(?:booked|scheduled|reserved|planned) (?:for|on)$", before):
            role = SCHEDULED
    if requested and role and requested != role:
        return 0, 0
    if requested == OCCURRED and (
        condition or w.src["condition"] or re.search(FUTURE, span, re.IGNORECASE)
    ):
        return 0, 0
    if question and not w.src["event"]:
        return 0, 0
    if fields["ordinal"] and ordinal(near) != fields["ordinal"]:
        return 0, 0
    verbs = [
        j
        for j, t in enumerate(near, 1)
        if fields["verb"] and action(t.lower()) == fields["verb"]
    ]
    actor = 0
    if fields["who"] and verbs:
        j = min(verbs, key=lambda v: abs(v - near.index("TARGET") - 1))
        for i in range(j - 1, max(0, j - 6), -1):
            who, role_name = participant(near, i, j, True)
            if who in ("speaker", "group", fields["who"]) or (
                who and i == j - 1 and near[i - 1].istitle()
            ):
                if who != fields["who"] or (
                    fields["wanted"] and role_name and role_name != fields["wanted"]
                ):
                    return 0, 0
                actor = 1
                break
    overlap = obj & features(" ".join(near))
    exact = matches(w.src, scope, ask)
    if not exact and (not overlap or (not verbs and len(overlap) < 2)):
        return 0, 0
    support = len(overlap) + int(bool(verbs)) + int(exact)
    points = sum(1 + int(len(v) >= 7 or v.isdigit()) for v in overlap)
    points += (
        2 * int(bool(verbs))
        + actor
        + 2 * int(bool(requested and role == requested))
        + 3 * int(exact)
    )
    if points < 3:
        return 0, 0
    return points, support


def bid(scope, old, locked, previous=0, options=()):
    # Preserve competitors on equal scores. ID order is only for stable traces.
    ranked = sorted(options, key=lambda r: (-r[0], r[1]))
    points, uid, count = ranked[0] if ranked else (0, 0, 0)
    return {
        "scope": scope,
        "source": scope,
        "old": old,
        "challenger": uid,
        "protectedChoice": locked,
        "visible": bool(uid),
        "compatible": bool(count),
        "support": count,
        "previous": previous,
        "points": points,
        "runner": ranked[1][0] if len(ranked) > 1 else 0,
    }


def propose(x, other):
    if (
        not x["protectedChoice"]
        and x["scope"]
        and x["source"] == x["scope"]
        and x["visible"]
        and x["compatible"]
        and x["support"] > 0
        and x["challenger"] > 0
        and x["challenger"] not in (other, x["old"])
        and x["previous"] + 2 <= x["points"]
        and x["runner"] < x["points"]
    ):
        return x["challenger"]
    return x["old"]


def choose(x, y):
    v = propose(x, y["old"])
    return x["old"] if v == propose(y, x["old"]) else v


def outcome(row):
    v = choose(row["a"], row["b"])
    return [v, v if row["verified"] and row["checked"] == v else 0]


def verify(rows):
    for i in range(0, len(rows), 600):
        batch = rows[i : i + 600]
        assert proof("Reconsider", batch) == [outcome(r) for r in batch]
    print(len(rows), "reconsideration checks matched Lean", flush=True)


def retain(original, proposed, verified, checks):
    checks.append({"original": original, "proposed": proposed, "verified": verified})
    return proposed if not original or (proposed and proposed == verified) else original


def verify_retention(checks):
    expected = [retain(c["original"], c["proposed"], c["verified"], []) for c in checks]
    assert proof("Retention", checks) == expected
    print(len(checks), "retention decisions matched Lean", flush=True)
