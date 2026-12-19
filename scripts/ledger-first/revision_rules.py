"""Independent schedule changes. A proposed date can exist without an old booking."""

import re

from neighbor_trial import proof
from participant_roles import key, revision
from speech_roles import project

CHANGE = r"(?:rescheduled|postponed)"
MULTIPLE = r"\b(?:two|three|four|both|several|multiple|each|every|either|and|or|\d+)\b"
WEAK = r"\b(?:it|them|one|something|that|this|those|they|he|she|i|we|you)\b"


def describe(span):
    """Extract a conservative activity phrase, never a booking identity."""
    left, right = re.split(rf"\b{CHANGE}\b", span.lower(), maxsplit=1)
    if re.search(r"\btarget\s+(?:and|or|through|to)\s+\d", right):
        return "multiple", ""
    obj = re.split(r"\b(?:for|to)\s+target\b", right)[0].strip()
    if not obj:
        left = re.split(r"\bthat\s+", left)[-1]
        noun = re.search(
            r"\b(?:my|our|the|a|an)\s+([\w'-]+(?:\s+[\w'-]+){0,5}?)\s+(?:(?:has been|was|is|got)\s+)?$",
            left,
        )
        if not noun:
            return "unresolved", ""
        obj = noun[1]
    obj = re.sub(r"^(?:the|a|an|my|our)\s+", "", obj)
    if re.search(MULTIPLE, obj):
        return "multiple", ""
    if (
        re.search(WEAK, obj)
        or len(obj.split()) < 2
        or not re.fullmatch(r"[\w' -]+", obj)
    ):
        return "unresolved", ""
    return "named", obj


def ingest(records):
    """Use only the already masked local evidence. Preserve UID, day precision and turn."""
    plans = {}
    revisions = {}
    for r in records:
        span, methods, x, _ = project(r)
        uid = r["uid"]
        valid = not any(
            x[k] for k in ("question", "uncertain", "denied", "qualified", "deadline")
        )
        change = (
            revision(span)
            and valid
            and len(re.findall(rf"\b{CHANGE}\b", span, re.IGNORECASE)) == 1
        )
        if not change and 4 not in methods["agreement"]:
            continue
        stamp = r["year"] * 10000 + r["month"] * 100 + r["day"]
        plan = {
            "uid": uid,
            "scope": r["scope"],
            "turn": r["turn"],
            "stamp": stamp,
            "key": key(span),
        }
        if change:
            target, phrase = describe(span)
            revisions[uid] = plan | {"target": target, "phrase": phrase, "span": span}
        else:
            plans[uid] = plan
    return plans, revisions


def anchor(phrase, ref, other):
    if not phrase:
        return False
    pattern = r"\b" + re.escape(phrase) + r"\b"
    return bool(
        re.search(pattern, ref, re.IGNORECASE)
        or (
            re.search(r"\bit\b", ref, re.IGNORECASE)
            and re.search(pattern, other, re.IGNORECASE)
        )
    )


def output(x):
    eligible = (
        x["requested"] == 4
        and x["explicitChange"]
        and x["anchor"]
        and (x["standalone"] or x["attached"])
    )
    return [
        4 if eligible else 0,
        x["day"] if eligible and x["attached"] and x["day"] >= 10000 else 0,
    ]


def linked(x):
    return bool(
        x["grounded"]
        and x["oldId"] != x["newId"]
        and x["oldScope"] == x["newScope"] > 0
        and x["earlier"] < x["reported"] <= x["since"] <= x["cut"]
        and (not x["untilTick"] or x["cut"] < x["untilTick"])
        and x["parents"] == x["children"] == 1
        and min(x["oldDay"], x["newDay"]) >= 10000
        and x["oldDay"] != x["newDay"]
    )


def verify(links, offers):
    assert proof("ScheduleRevision", {"links": links, "offers": offers}) == [
        [linked(x) for x in links],
        [output(x) for x in offers],
    ]
