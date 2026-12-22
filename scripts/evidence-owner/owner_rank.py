"""Independent passage scores and a question-only cue for the likely source."""

import re
from typing import NamedTuple

from contribution import OUT, REV, TIME, TOKEN, request
from local_score import parts
from preference import ASSISTANT, COMMON, QUOTES, USER
from protect import trade
from review import CUE

ARMS = (
    "owner",
    "neutral_pair",
    "explicit_only",
    "reply_score",
    "body_score",
    "direct_pair",
    "guided_pair",
    "compact_pair",
)
SOURCES = ("user", "reply", "both", "unknown")
ADVICE = re.compile(
    r"\b(?:you (?:recommended|suggested|advised|provide|gave|proposed|offered|sent|explained|helped|designed|created)|your (?:ideas?|tips?|instructions?|examples?|solutions?|plans?)|(?:did|have|had) you (?:recommend|suggest|give|offer|advise|explain|provide|list|show|send)|(?:advice|recommendations?|suggestions?) (?:that )?i (?:received|got))\b"
)
PERSONAL = re.compile(
    r"\b(?:my|mine|i (?:want|prefer|need|like|love|hate|feel|plan|decide|choose)\w*)\b"
)
TOGETHER = re.compile(
    r"\b(?:conversation|discussed|discussion|exchange|recap|summary|summarize)\b"
)
TIME_Q = re.compile(
    r"\b(?:when|what (?:time|day|date)|which (?:day|month|year)|how long)\b"
)
NUMBER_Q = re.compile(
    r"\b(?:how (?:many|much|often)|average|total|number of|price|cost)\b"
)
RESULT_Q = re.compile(r"\b(?:outcome|result|status|completed|failed|succeeded)\b")
PLAN = re.compile(
    r"\b(?:plan(?:s|ned|ning)? to|hop(?:e|ing) to|might|will|intends? to|expect(?:s|ed)? to)\b"
)
ACTUAL = re.compile(r"\b(?:actually|completed|finished|occurred|happened)\b")


def owner(text):
    t = " ".join(QUOTES.sub(" ", text).lower().split())
    u = bool(USER.search(t))
    a = bool(ASSISTANT.search(t) or ADVICE.search(t))
    if u and a:
        return "both"
    if a:
        return "reply"
    if COMMON.search(t) or TOGETHER.search(t):
        return "both"
    if u or PERSONAL.search(t):
        return "user"
    return "unknown"


class Query(NamedTuple):
    role: str
    words: set
    kind: str
    actual: bool


def question(text):
    t = text.lower()
    kind = (
        "number"
        if NUMBER_Q.search(t)
        else "time"
        if TIME_Q.search(t)
        else "outcome"
        if RESULT_Q.search(t)
        else ""
    )
    return Query(owner(t), request(t)[0], kind, bool(ACTUAL.search(t)))


def unit(text, vocab):
    t = text.lower()
    words = set(TOKEN.findall(t))
    match = words & vocab
    if not match:
        return None
    kinds = set()
    if words & TIME or any(":" in w or (w.isdigit() and len(w) == 4) for w in words):
        kinds.add("time")
    if any(w[0].isdigit() for w in words):
        kinds.add("number")
    if words & OUT:
        kinds.add("outcome")
    return (
        match,
        kinds,
        bool(PLAN.search(t)),
        "?" in text or text.startswith((">", '"', "“")),
    )


def extract(text, vocab):
    return [u for piece in parts(text) if (u := unit(piece, vocab))]


class Side(NamedTuple):
    peak: int
    answer: int
    body: int
    body_answer: int


def side(q, units):
    peak = answer = 0
    whole = set()
    valid = set()
    supplied = False
    for tokens, kinds, planned, ask in units:
        overlap = q.words & tokens
        if not overlap:
            continue
        n = len(overlap)
        peak = max(peak, n)
        whole.update(overlap)
        if ask or (q.actual and planned):
            continue
        valid.update(overlap)
        if not q.kind or q.kind in kinds:
            answer = max(answer, n)
            supplied = True
    return Side(peak, answer, len(whole), len(valid) if supplied else 0)


def merit(role, p, r, arm):
    left, right = (p.body, r.body_answer) if arm == "body_score" else (p.peak, r.answer)
    if arm == "neutral_pair":
        role = "reply"
    if role == "user" or (role == "unknown" and arm == "explicit_only"):
        return 0
    if role == "both" and not left:
        return 0
    if right < 2 and not (right and left and role in ("both", "reply")):
        return 0
    return 4 * right + (0 if arm == "reply_score" else min(3, left))


def exchange(
    arm,
    role,
    sides,
    eligible,
    movable,
    protected,
    fees,
    free,
    hits,
    base,
    boost,
    cap,
    *,
    order=None,
):
    values = {k: merit(role, p, r, arm) for k, (p, r) in sides.items()}
    # Scores dominate route tie-breakers. Preserve every already qualifying body.
    removable = {k for k in movable - protected if not values[k]}
    score = {
        k: v * 10**9 + base.get(k, 0) + (0 if arm == "direct_pair" else boost.get(k, 0))
        for k, v in values.items()
    }
    queue = sorted(
        (k for k in eligible if values[k] and (arm != "guided_pair" or k in hits)),
        key=lambda k: (-score[k], k),
    )
    if order is not None:
        queue = order(queue, score)
        assert len(queue) == len(set(queue)) and set(queue) <= eligible
    limit = min(cap, 2000) if arm == "compact_pair" else cap
    take, drop, stats = trade(queue, removable, score, fees, free, limit)
    assert set(take) <= eligible and set(drop) <= removable
    assert sum(fees[k] for k in take) <= min(limit, free + sum(fees[k] for k in drop))
    return take, drop, queue, stats


def correction(text):
    return CUE.search(text) or bool(REV.intersection(TOKEN.findall(text.lower())))
