"""Classify what each dated phrase supports without looking at any question."""

import re

from choice_ingest import CONDITIONAL, STOP
from event_year import AGO, CLOCK, RELAY, clock_reading
from field_retain import mentions
from joint_refs import ASK
from witness_gate import REJECT, role

# Clauses can end before a question, a comparison or another independently dated action.
TAIL = re.compile(r"""(?ix)
   (?:[,;:]\s*|\s+(?:and|so|but)\s+|\s+[-—–]\s+)
   (?=(?:what|why|how|where|when|should|could|would|can|do|is|any)\b)
   |\b(?:before|after|ahead\s+of|prior\s+to|later\s+than)\b
   |\b(?:with|but|and)\s+(?=(?:(?:the|a|my|our|its)\s+)?(?:due|deadline|scheduled|planned|actual)\b)
""")
BOUND = re.compile(
    r"\b(?:before|after|prior to|later than|earlier than|ahead of|since|until|as of|from|between|through)\s*$",
    re.IGNORECASE,
)
DEADLINE = re.compile(
    r"\b(?:by|no later than|due(?:\s+(?:on|by))?|deadline(?:\s+(?:is|was|of|on|for))?)\s*$",
    re.IGNORECASE,
)
SCHEDULE = re.compile(
    r"\b(?:scheduled|booked|planned|expected|set)\s+(?:to\s+\w+\s+)?(?:for|on)\s*$",
    re.IGNORECASE,
)
DONE = re.compile(
    r"\b(?:completed|finished|attended|collected|submitted|arrived|started|began|met|moved|did|had|received|paid|bought|sent|launched|visited|opened|closed|returned|fixed|took|left|ended|passed|signed|repaired)\b",
    re.IGNORECASE,
)
DANGER = re.compile(
    r"\b(?:correction|incorrect|wrong|mistaken|retract\w*|cancel\w*|reschedul\w*|revised|superseded|withdrawn|instead|hypothetical|if|unless|either|or|never|not)\b|n['’]t\b",
    re.IGNORECASE,
)
AMBIG = re.compile(
    r"\b(?:about|around|approx\w*|roughly|possibly|perhaps|uncertain|unlikely)\b",
    re.IGNORECASE,
)
CLOCK_CAUTION = re.compile(
    r"\b(?:possibly|unsure|uncertain|approx\w*|glare|unclear|maybe|could|might|looked like|around|roughly|no clear time)\b",
    re.IGNORECASE,
)


def classify(text, dates, blocked, preceding=""):
    offsets = list(mentions(text))
    if [[y, m, d] for _, _, m, d, y in offsets] != dates:
        return []
    # Do not lift an inherited block when its origin cannot be reconstructed.
    inherited = blocked and not (
        REJECT.search(text) or STOP.search(text) or ASK.match(text)
    )
    prior = re.split(r"[.!?;\n]", preceding)[-1]
    inherited |= bool(
        CONDITIONAL.search(prior) or STOP.search(prior) or ASK.match(prior.strip())
    )
    unsafe = bool(
        inherited or ASK.match(text) or STOP.search(text) or DANGER.search(text)
    )
    result = []
    start = 0
    for i, (a, b, m, d, y) in enumerate(offsets):
        limit = offsets[i + 1][0] if i + 1 < len(offsets) else len(text)
        edge = TAIL.search(text, b, limit)
        end = edge.start() if edge else limit
        section = text[start:end]
        prefix = text[start:a]
        if DEADLINE.search(prefix):
            kind = "D"
        elif BOUND.search(prefix):
            kind = "B"
        elif SCHEDULE.search(prefix):
            kind = "S"
        else:
            kind = role(section)
        # Before / after a separate clause can leave an explicit action intact.
        positive = bool(DONE.search(prefix) or kind in ("D", "S"))
        checked = (
            re.sub(
                r"^\s*(before|after)\s+(?=(?:the )?deadline\b)",
                "",
                section,
                flags=re.IGNORECASE,
            )
            if i and kind == "D"
            else section
        )
        suffix = text[end:]
        detached = bool(
            suffix
            and not re.match(
                r"^(?:[,;:]|\s+)(?:\s*(?:and|so|but|[-—–]))?\s*(?:what|why|how|where|when|should|could|would|can|do|is|any)\b",
                suffix,
                re.IGNORECASE,
            )
            and re.search(
                r"\?|\b(?:maybe|unsure|probably|perhaps|uncertain|possibly|might)\b",
                suffix,
                re.IGNORECASE,
            )
        )
        risk = bool(
            detached
            or unsafe
            or ASK.match(section.strip())
            or REJECT.search(checked)
            or AMBIG.search(section)
            or (blocked and not positive)
        )
        if len(offsets) > 1 and (
            not edge and i + 1 < len(offsets) or (i and start == a)
        ):
            risk = True
        result.append((a, b, kind, risk))
        start = end
    return result


def effective(x, fields, policy):
    """Per-mention eligibility bits consumed by the unique-choice gate."""
    if policy == "baseline":
        return [(x["role"], x["blocked"]) for _ in x["dates"]]
    if not fields:
        return []
    return [
        (
            x["role"] if policy == "caution" and k != "B" else k,
            x["blocked"] if policy == "role" else risk,
        )
        for _, _, k, risk in fields
    ]


def select(wanted, fields, multi):
    if not wanted or (not multi and len(fields) != 1):
        return None
    indices = [i for i, (k, risk) in enumerate(fields) if k == wanted and not risk]
    return indices[0] if len(indices) == 1 else None


def clock_scope(text, reference, receipt, bounded, local):
    if RELAY.search(text):
        return "relay", None
    if re.search(
        r"\b(?:correction|wrong time|not at|actually at|cancelled)\b",
        text,
        re.IGNORECASE,
    ):
        return "correction", None
    parts = re.split(r"(?<=[.!?])\s+", text)
    visible = (
        " ".join(x for x in parts if CLOCK.search(x) or AGO.search(x))
        if local
        else text
    )
    if CLOCK_CAUTION.search(visible):
        return "qualified", None
    return clock_reading(visible, reference, receipt, bounded)
