"""Question-only temporal intent. No evidence, benchmark IDs or dates as inputs."""

import re
from enum import IntEnum

from answer_passages import DEAD, DONE
from role_rules import PAST


class Ask(IntEnum):
    UNKNOWN = 0
    ACTUAL = 1
    COMPLETE = 2
    DECISION = 3
    SCHEDULE = 4
    DEADLINE = 5
    NOMINAL = 6


def classify(fragment):
    s = " ".join(fragment.lower().strip(" .,?!").split())

    def has(pattern):
        return bool(re.search(r"\b(?:" + pattern + r")\b", s))

    if not s or has(
        r"if|unless|maybe|might|could|would|should|not|never|no|\w+n['’]t|or"
    ):
        return Ask.UNKNOWN
    # A decision is not the date chosen. Explicit targets override the booking verb.
    target = has(
        r"(?:scheduled|rescheduled|booked|planned|set) for|what (?:day|date) (?:did|have) .+ for$"
    )
    booking = has(
        r"(?:decid(?:e|ed|ing)|decision|booking|cancell?ation|cancel(?:led|ed)?|rescheduling)"
    ) or has(
        r"(?:i|we|he|she|they|did \w+) (?:first |originally )?(?:book(?:ed)?|(?:re)?schedule(?:d)?|plan(?:ned)?)"
    )
    future = has(
        r"will|upcoming|expected|intended|due to (?:start|finish)|going to|supposed to|set to"
    )
    plan = (
        target
        or future
        or has(r"planned|scheduled|rescheduled|booked|tentative|proposed|projected")
    )
    deadline = has(DEAD) and "due to " not in s
    completed = has(DONE) or has(r"done|finished|ended")
    happened = has(
        r"attendance|attended|participated|visited|actually|happened|took place|occurred|went|showed up|was held|arrived"
    )
    if deadline:
        return (
            Ask.UNKNOWN
            if happened
            or booking
            or plan
            or completed
            and not has(r"completion deadline")
            else Ask.DEADLINE
        )
    if (
        happened or has(r"completed|finished|attend|joined|started") and not future
    ) and (plan or booking):
        return Ask.UNKNOWN
    if booking and not target:
        return Ask.UNKNOWN if future or completed else Ask.DECISION
    if plan:
        if (
            not future
            and has(r"did|have|had|attend|completed|finished|joined|started")
            and not target
        ):
            return Ask.UNKNOWN
        return Ask.SCHEDULE
    if completed:
        return Ask.COMPLETE
    if (
        happened
        or set(s.split()) & (PAST - {"was", "were", "set"})
        or has(r"\w{3,}ed|attend|start|begin|end|arrival|departure|return")
    ):
        return Ask.ACTUAL
    if has(r"when|what|how|who|was|were|that|which|to|and|i|we|they|he|she|\w+ing the"):
        return Ask.UNKNOWN
    if re.match(
        r"^(?:(?:the|a|an|my|our|their|his|her|first|last|next|final)\s+|\w+['’]s\s+)\S",
        s,
    ):
        return Ask.NOMINAL
    return Ask.UNKNOWN


def compile_roles(ask, qualified):
    """Return compatible stored roles. Nominal fallback only retrieves a labeled plan."""
    if ask == Ask.NOMINAL:
        return (4,) if qualified else ()
    if ask == Ask.ACTUAL:
        return (1, 2)
    return (int(ask),) if Ask.COMPLETE <= ask <= Ask.DEADLINE else ()


def label(ask, qualified):
    roles = compile_roles(ask, qualified)
    return roles[0] if roles else 0
