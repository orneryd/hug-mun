"""Bind uncertainty to individual predicates without changing the event or date."""

import re

from claim_links import link, valid, within
from neighbor_trial import proof

ARMS = ("prior", "boundary", "luna", "both")
AUX = r"(?:do|did|does|can|could|will|would|should|may|might|am|is|are|was|were|have|has|had)"
QUESTION = rf"(?:(?:how|why|what|when|where|who|which)\b|{AUX}\s+(?:i|you|he|she|they|we|it|the|my|our|there)\b)"
SUBJECT = r"(?:i|you|we|they|it|he|she|there|my \w+|the \w+|our \w+)"
NEXT = rf"(?:{SUBJECT}\s+(?:{AUX}|must|shall|\w+ed|went|took|got|saw|paid|need|want|think|feel|know|plan)\b|{QUESTION})"
MOD = r"\b(?:not|never|if|whether|unless|maybe|probably|perhaps|might|could|would|possibly|allegedly|reportedly|denied|supposed|tentative|pending|hypothetical|uncertain|unsure|or|approximately|around)\b|n['’]t\b"
TYPES = ("unknown", "action", "date", "other")


def blocks(field, m):
    return not m["witnessed"] or m["target"] not in (1, 2, 3) or m["target"] == field


def free(field, r):
    return not any(blocks(field, m) for m in r["mods"])


def admit(r):
    return bool(
        r["grounded"]
        and r["actionClear"]
        and r["dateClear"]
        and free(1, r)
        and free(2, r)
    )


def verify(pairs):
    for i in range(0, len(pairs), 350):
        batch = pairs[i : i + 350]
        expected = [
            [
                free(1, x),
                free(2, x),
                free(1, y),
                free(2, y),
                admit(x),
                admit(y),
                admit(x) and admit(y),
            ]
            for x, y in batch
        ]
        assert proof("QualifierScope", batch) == expected
    print(len(pairs), "paired scope decisions matched Lean", flush=True)


def bounds(words, c):
    """Zero-based, half-open range. Keep guards and alternatives unless a new subject takes over."""
    t = words.index("TARGET")
    start = max([0] + [j + 1 for j in range(t) if words[j] in ".;!?"])
    stop = next(
        (j + 1 for j in range(t + 1, len(words)) if words[j] in ".;!?"), len(words)
    )
    core = min(t, c["predicate"] - 1, c["action"] - 1)
    lo, hi = start, stop
    for j in range(start, stop):
        if words[j].casefold() not in {",", "but", "and", "so", "yet"}:
            continue
        if core <= j <= t:
            continue
        k = j + 1
        if k < stop and words[k].casefold() in {"and", "but", "so", "yet"}:
            k += 1
        text = " ".join(words[k:stop]).lower()
        if not re.match(NEXT, text):
            continue
        if j < core:
            # Do not detach an antecedent condition or an umbrella question.
            prefix = " ".join(words[start:j]).lower()
            if re.search(
                r"\b(if|unless|whether|assuming|provided|suppose|assuming|perhaps|maybe)\b",
                prefix,
            ) or re.match(QUESTION, prefix):
                continue
            lo = k
        elif j > t:
            hi = j
            break
    return start, stop, lo, hi


def projection(words, c, action, lo, hi):
    t = words.index("TARGET") + 1
    original = link(words, c, action)
    if not (
        1 <= c["lo"] <= t <= c["hi"] <= len(words)
        and within(c)
        and all(lo < j <= hi for j in [c["action"], c["predicate"], c["cue"], t])
    ):
        return original | {"anchored": False}
    ptr = {k: c[k] - lo for k in ("action", "predicate", "cue")}
    return link(words[lo:hi], c | ptr | {"lo": 1, "hi": hi - lo}, action)


def reading(grounded, mods, action=True, day=True):
    return {
        "grounded": bool(grounded),
        "actionClear": bool(action),
        "dateClear": bool(day),
        "mods": mods,
    }


def attach(words, c, action, model):
    base = link(words, c, action)
    start, stop, lo, hi = bounds(words, c)
    t = words.index("TARGET") + 1
    scoped = projection(words, c, action, lo, hi)
    # The prior parser still checks the local predicate, state, time role and connector.
    rules = []
    for i, w in enumerate(words[start:stop], start + 1):
        if not (re.search(MOD, w.lower()) or w == "?" or w == "OTHER"):
            continue
        if not lo < i <= hi:
            field = 3
        elif w in ("?", "OTHER") or w.lower() in ("if", "unless", "whether", "or"):
            field = 0
        elif w.lower() in ("around", "approximately") or i > t:
            field = 2
        else:
            field = 1
        rules.append({"target": field, "witnessed": True})
    a = reading(valid(scoped), rules)
    # Luna may disagree about a cue. It cannot detach a condition just by
    # shortening its proposed span. Independent boundaries must corroborate it.
    modifiers = []
    for m in model.get("modifiers", []):
        p, q = m["cue"], m["governor"]
        field = TYPES.index(m["target"])
        witness = bool(p and q)
        if field == 3:
            witness = witness and (max(p, q) <= lo or min(p, q) > hi)
        modifiers.append({"target": field, "witnessed": witness})
    span = bool(
        model
        and 1 <= model["lo"] <= min(c["action"], c["predicate"], t)
        and max(c["action"], c["predicate"], t) <= model["hi"] <= len(words)
    )
    b = reading(
        valid(scoped) and span,
        modifiers,
        model.get("action") == "clear",
        model.get("date") == "clear",
    )

    def gate(ok):
        return scoped | {"anchored": scoped["anchored"] and ok}

    return (
        {
            "prior": base,
            "boundary": gate(admit(a)),
            "luna": gate(admit(b)),
            "both": gate(admit(a) and admit(b)),
        },
        [a, b],
        (lo + 1, hi),
    )
