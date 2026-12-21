"""Preserve the words suggesting a date role. Even exact words never authorize an event."""

import re

from role_rules import PAST

LOCAL = [
    ("deadline", r"(?:due|deadline|cutoff)(?: is| was)?(?: on| of| for| by)?"),
    ("scheduled", r"(?:scheduled|rescheduled|planned|booked|intended|expected) for"),
    ("completed", r"(?:finished|completed|ended) on"),
    ("decision", r"(?:decided|rescheduled|booked|scheduled|cancelled|canceled) on"),
    (
        "occurred",
        r"(?:took place|happened|occurred|was held|"
        + "|".join(
            map(
                re.escape,
                sorted(
                    PAST - {"set", "was", "were", "planned", "expected", "intended"}
                ),
            )
        )
        + r") on",
    ),
]
PATTERNS = [(role, re.compile(r"\b" + p + r"\s*$", re.IGNORECASE)) for role, p in LOCAL]
BLOCK = re.compile(
    r"\b(?:no|not|never|unless|if|instead|correction|incorrect|maybe|might|would|could|will|should|\w+n['’]t)\b",
    re.IGNORECASE,
)


def hint(row):
    _, kind, _, role, issue, _, quote, start, _ = row
    if kind != "date" or role != "unknown" or issue == "report_clock":
        return None
    prefix = quote[:start]
    if BLOCK.search(prefix):
        return None
    for role, pattern in PATTERNS:
        m = pattern.search(prefix)
        if m:
            return {
                "suggested_role": role,
                "cue": m[0].rstrip(),
                "start": m.start(),
                "end": m.start() + len(m[0].rstrip()),
                "status": "unconfirmed",
            }
    return None
