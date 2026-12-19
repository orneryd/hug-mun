"""Classify a masked clause before attaching its time. No reader, question or labels."""

import re
from datetime import date
from itertools import pairwise

from answer_passages import roles
from role_rules import PAST

QUESTION = r"(?:why|who|where|when|which|how|what|whose|did|does|do|is|was|were|are|has|have|had|can|could|would|should|will|may|might)\b"
SUBJECT = r"(?:i|we|they|he|she|it|you|the|my|our|their)\b"
UNCERTAIN = r"\b(?:might|maybe|may|possibly|perhaps|seems?|allegedly|probably|apparently|uncertain|unsure|would|could|should|guess|believe|think|suppose|pretend|imagine|rumou?r|unclear|doubt)\b"
NEG = r"\b(?:not|never|neither|no longer|\w+n['’]t)\b"
INTENT = r"\b(?:will|shall|plan(?:s|ned|ning)?|scheduled|going to|intend(?:ed|s)?|expected|hope|hoping|aim(?:ing)?|want(?:ed)?|need to|propos(?:e|ed)|upcoming|booked|set to|due to|goal is|aim to|looking forward to|scheduled to|wish to|want to|\w+['’]ll)\b"
DEADLINE = r"\b(?:deadline|due|cutoff|must|no later than|required by)\b"
FUZZY = r"\b(?:around|about|roughly|approximately|circa|near|before|after|since|until|prior to|by|from|through|between|earlier than|later than)\s+(?:the\s+)?TARGET\b"
DONE = {"finished", "completed", "concluded", "ended", "finalized"}
DECISION = {
    "decided",
    "agreed",
    "cancelled",
    "canceled",
    "rescheduled",
    "scheduled",
    "postponed",
}
ACTIONS = (
    (PAST - {"was", "were", "had", "did", "set", "read"})
    | DONE
    | DECISION
    | {
        "picked",
        "started",
        "purchased",
        "arrived",
        "returned",
        "submitted",
        "launched",
        "signed",
        "moved",
        "visited",
        "opened",
        "closed",
        "delivered",
        "repaired",
        "fixed",
        "attended",
        "joined",
        "happened",
        "recommended",
        "obtained",
        "began",
        "graduated",
        "published",
        "received",
        "released",
        "installed",
        "ordered",
        "accepted",
        "registered",
        "applied",
        "passed",
        "reached",
        "achieved",
        "changed",
        "reported",
        "announced",
        "approved",
        "created",
        "confirmed",
        "shipped",
        "hosted",
    }
)


def has(pattern, text):
    return bool(re.search(pattern, text, re.IGNORECASE))


def parts(window):
    """Preserve offsets in the supplied tokens. Never extend a truncated window."""
    tokens = window.split()
    if tokens.count("TARGET") != 1:
        raise ValueError("expected one masked date")
    j = tokens.index("TARGET")
    start = max([i + 1 for i in range(j) if tokens[i] in ".!?;"] or [0])
    end = next(
        (i + 1 for i in range(j + 1, len(tokens)) if tokens[i] in ".!?;"), len(tokens)
    )
    sentence = " ".join(tokens[start:end])
    conditional = has(
        r"\b(?:if|unless|assuming|provided that|whether|supposing)\b", sentence
    )
    question = bool(re.match(QUESTION, sentence, re.IGNORECASE))
    cuts = [start]
    for i in range(start + 1, end - 1):
        word = tokens[i].lower()
        tail = " ".join(tokens[i + 1 : end])
        if word == "," and re.match(
            r"(?:(?:and|so|but) )?" + QUESTION, tail, re.IGNORECASE
        ):
            cuts.append(i + 1)
        elif word in {"and", "but", ",", "then"} and re.match(
            SUBJECT, tail, re.IGNORECASE
        ):
            before = " ".join(tokens[start:i])
            if has(r"\b(?:OTHER|TARGET)\b", before) and (
                has(r"\b(?:OTHER|TARGET)\b", tail) or word == "but"
            ):
                cuts.append(i + 1)
        elif (
            word in {"before", "after"}
            and has(r"\b(?:OTHER|TARGET)\b", tail)
            and has(r"\b(?:OTHER|TARGET)\b", " ".join(tokens[start:i]))
        ):
            cuts.append(i)
    cuts.append(end)
    a, b = next((a, b) for a, b in pairwise(cuts) if a <= j < b)
    while b > j + 1 and tokens[b - 1] in {",", "and", "but", "then"}:
        b -= 1
    span = " ".join(tokens[a:b])
    return (
        span,
        a,
        b,
        conditional,
        question or bool(re.match(QUESTION, span, re.IGNORECASE)) or "?" in span,
    )


def classify(r):
    span, a, b, conditional, question = parts(r["window"])
    tokens = span.split()
    j = tokens.index("TARGET")
    low = span.lower()
    before = " ".join(tokens[:j]).lower()
    after = " ".join(tokens[j + 1 :]).lower()
    candidates = [(i, t.lower()) for i, t in enumerate(tokens) if t.lower() in ACTIONS]
    cue, verb = candidates[0] if len(candidates) == 1 else (-1, "")
    denied = has(NEG, span)
    modal = has(UNCERTAIN, span)
    intent = has(INTENT, span)
    deadline = has(DEADLINE, span)
    qualified = has(FUZZY, span) or bool(
        re.match(r"(?:or|to|through|[-–—])\s+other\b", after)
    )
    scope = "OTHER" not in tokens
    # Do not promote an introductory question, a denial, or a conditional consequence.
    uncertain = (
        conditional
        or modal
        or has(r"\b(?:correction|instead|except|unconfirmed)\b", span)
    )
    speech = (
        "question"
        if question
        else "conditional"
        if conditional
        else "denial"
        if denied
        else "qualified"
        if modal or qualified
        else "constraint"
        if deadline
        else "intention"
        if intent
        else "assertion"
    )
    local = bool(re.search(r"\bon$", before) or j == 0 and after.startswith(", "))
    explicit_due = (
        has(
            r"\b(?:due|deadline|cutoff)(?: date)?(?: is| was| of| for| on| by| :){0,2}$",
            before,
        )
        or has(r"^(?:deadline|cutoff)\b", after)
        or deadline
        and before.endswith(" by")
    )
    plan_link = bool(re.search(r"\b(?:on|for|to|starting|scheduled|planned)$", before))
    # A plan or due date may itself be reported accurately without proving performance.
    role = 0
    if deadline and explicit_due:
        role = 5
    elif intent and plan_link and not deadline:
        role = 4
    elif (
        verb
        and local
        and not (deadline or intent)
        and (cue < j and j - cue <= 14 or cue > j and j <= 1)
    ):
        role = 2 if verb in DONE else 3 if verb in DECISION else 1
    if role in (1, 2, 3) and (
        has(
            r"\b(?:to be|supposed|considering|trying|expect|wish|or|that|until|apparently|alleged|hypothetical)\b",
            span,
        )
        or not has(
            r"\b(?:i|we|she|he|you|they|it|was|were|has|have|had|my|our|the)\b", low
        )
        and not any(t.istitle() and t != "TARGET" for t in tokens[:cue])
    ):
        role = 0
    # A raw actor is only a token reference. Do not resolve pronouns.
    actor = 0
    if cue > 0:
        t = tokens[cue - 1]
        if (
            t.isalpha()
            and t.istitle()
            and t.lower()
            not in {
                "i",
                "he",
                "she",
                "it",
                "we",
                "you",
                "they",
                "the",
                "my",
                "on",
                "there",
                "that",
                "our",
            }
        ):
            actor = a + cue
    evidence = {
        "kind": role,
        "question": question,
        "uncertain": uncertain,
        "denied": denied,
        "intent": intent,
        "deadline": deadline,
        "qualified": bool(qualified),
        "local": scope,
        "year": r["year"],
        "actor": actor,
        "action": a + cue + 1 if cue >= 0 else 0,
    }
    return span, a, b, speech, evidence


def promote(x):
    k = x["kind"]
    safe = x["local"] and not any(x[f] for f in ("question", "denied", "uncertain"))
    if not safe:
        return 0
    if k == 5 and x["deadline"]:
        return 5
    if k == 4 and x["intent"] and not x["qualified"] and not x["deadline"]:
        return 4
    if (
        1 <= k <= 3
        and x["action"]
        and not (x["intent"] or x["deadline"] or x["qualified"])
    ):
        return k
    return 0


def project(r):
    span, a, b, speech, x = classify(r)
    k = promote(x)
    valid = True
    try:
        date(r["year"] or 2000, r["month"], r["day"])
    except ValueError:
        valid = False
    if not valid:
        raise ValueError("invalid source date")
    # Hold all earlier validated hints fixed in the boundary-only comparison.
    split = (
        roles(r | {"window": span}, True)
        if not x["question"] and not x["uncertain"]
        else set()
    )
    return (
        span,
        {
            "split": split,
            "fields": {k} if k else set(),
            "agreement": {k}
            if k and (k > 3 or (split and split <= {1, 2, 3}))
            else set(),
        },
        x,
        {"start": a, "stop": b, "speech": speech},
    )
