"""Freeze scoped answer facts before any benchmark scoring. Only use offered windows."""

import re
from datetime import date

from axes_trial import excerpt
from field_retain import mentions
from independent_gate import features, keys
from role_epochs import materialize
from role_extract import KINDS
from role_rules import PAST

DEAD = r"\b(?:due|deadline|cutoff)\b"
PLAN = r"\b(?:scheduled|plan(?:ned)?|upcoming|expected|intended|will|appointment)\b"
DONE = r"\b(?:finish(?:ed|ing)?|complet(?:e|ed|ion|ing))\b"
DECISION = r"\b(?:decid(?:e|ed|ing)|decision|rescheduled|cancelled|canceled)\b"
BLOCK = r"\b(?:not|never|no|if|might|maybe|would|could|should|possibly|apparently|around|about|roughly|instead|correction|(?:\w+)n['’]t)\b|\?"
BOUND = r"\b(?:before|after|since|until|prior to|by|between|from|through)\s+target\b"


def request(ref):
    text = ref.lower()
    for kind, pattern in [(5, DEAD), (3, DECISION), (4, PLAN), (2, DONE)]:
        if re.search(pattern, text):
            return kind
    return 1 if text.strip() else 0


def clause(window):
    if window.split().count("TARGET") != 1:
        return ""
    s = next(x for x in re.split(r"[.;!]|(?<=\?)\s+", window) if "TARGET" in x.split())
    if re.search(BLOCK, s.lower()) or "OTHER" in s.split():
        return ""
    return s.strip().lower()


def direct(s):
    """Small positive grammar. Require the predicate and date in the same clause."""
    if not s or re.search(BLOCK, s):
        return 0
    if re.search(DEAD, s):
        return (
            5
            if re.search(DEAD + r"(?: is| was)?(?: on| of| for| by| :)? target\b", s)
            else 0
        )
    if re.search(BOUND, s):
        return 0
    if re.search(PLAN, s):
        return (
            4
            if re.search(r"\b(?:scheduled|planned|expected|intended) for target\b", s)
            else 0
        )
    if re.search(
        r"\b(?:hope|want|intend|going to|aim|propose|need|cancelled|canceled|postponed|rescheduled|or)\b",
        s,
    ):
        return 0
    if " on target" not in " " + s:
        return 0
    verbs = PAST - {"was", "were", "had", "did", "set", "read"}
    verbs = verbs | {
        "started",
        "completed",
        "finished",
        "joined",
        "received",
        "purchased",
        "arrived",
        "submitted",
        "launched",
        "signed",
        "moved",
        "returned",
        "visited",
        "opened",
        "closed",
        "decided",
        "delivered",
        "repaired",
        "fixed",
        "attended",
    }
    hits = [w for w in s.split() if w in verbs]
    if len(hits) != 1 or re.search(r"\b(?:and|but|to|that|which|when)\b", s):
        return 0
    return (
        2 if hits[0] in ("finished", "completed") else 3 if hits[0] == "decided" else 1
    )


def roles(r, extra):
    s = clause(r["window"])
    if not s:
        return set()
    checked = {KINDS.index(x) for x in re.findall(r"\brole=(\w+)", r["attached"])}
    if 6 in checked or 7 in checked:
        return set()
    fresh = direct(s) if extra else 0
    if fresh:
        checked.add(fresh)
    if checked & {1, 2, 3} and (re.search(BOUND, s) or re.search(DEAD + "|" + PLAN, s)):
        return set()
    if len(checked - {1}) > 1 or (1 in checked and checked & {4, 5}):
        return set()
    return checked


def ledger(records, lab, method, *, approved=None):
    rows = []
    for uid, r in records.items():
        accepted = roles(r, method == "explicit") if approved is None else approved[uid]
        for role in sorted(accepted):
            rows.append(
                {
                    "event": str(uid),
                    "role": role,
                    "origin": uid,
                    "day": date_string(r),
                    "since": r["turn"],
                    "slot": 0,
                    "cue": 0,
                    "action": 0,
                    "link": 0,
                    "hint": method,
                }
            )
    result = {}
    for event, k, uid, stamp, *_ in materialize(lab, rows, method + ".log"):
        assert event == str(uid) and stamp == date_string(records[uid])
        result.setdefault(uid, set()).add(k)
    return result


def date_string(r):
    return f"{r['year']:04}-{r['month']:02}-{r['day']:02}"


def linked(ref, s):
    wanted = features(ref)
    shared = wanted & features(s)
    return bool(
        wanted
        and shared
        and len(shared) * 2 >= len(wanted)
        and keys(ref) <= keys(s)
        and set(re.findall(r"\b\d+\b", ref)) <= set(re.findall(r"\b\d+\b", s))
    )


def fact(r, scope, scope_id, ref, packet, ledger, *, requested=None):
    uid = r["uid"]
    kind = request(ref) if requested is None else requested
    s = clause(r["window"])
    stamp = (r["start"], r["end"], r["month"], r["day"], r["year"])
    evidence = r["text"] in excerpt(
        packet["evidence"], r["turn"]
    ) and stamp in mentions(r["text"])
    year = r["year"]
    try:
        value = date(year or 2000, r["month"], r["day"]).toordinal() if year else 0
    except ValueError:
        value = 0
        evidence = False
    types = ledger.get(uid, set())
    compatible = kind in types or (kind == 1 and 2 in types)
    return {
        "id": uid,
        "scope": scope_id if r["scope"] == scope else 0,
        "role": kind if compatible else 0,
        "value": value,
        "grounded": bool(evidence),
        "matched": linked(ref, s),
        "checked": bool(types),
    }
