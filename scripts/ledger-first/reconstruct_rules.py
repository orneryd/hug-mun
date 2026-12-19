"""Local source checks. An alias is a pointer for review, never an actor replacement."""

import re
from datetime import date

from fields_ingest import stem
from independent_gate import features, keys
from neighbor_trial import proof
from speech_roles import ACTIONS, DEADLINE, INTENT, NEG, UNCERTAIN, has, parts

RELAY = r"\b(?:relaying|quoting|citing|repeating|reportedly|heard that|was told)\b"
UNCLEAR = r"\b(?:if|unless|suppose|apparently|instead of|would|could|almost|mistaken|correction|wrong date|cancelled|canceled|rescheduled|postponed|corrected)\b"
PAST = {
    "took",
    "bought",
    "wrote",
    "replaced",
    "drove",
    "saw",
    "drifted",
    "got",
    "agreed",
    "received",
    "made",
}
SUBJECT = {
    "i",
    "we",
    "they",
    "he",
    "she",
    "you",
    "it",
    "car",
    "van",
    "compact",
    "hatchback",
    "vehicle",
    "driver",
}


def eligible(c):
    return bool(
        c["key"] > 0
        and c["owner"] == c["key"]
        and c["action"] > 0
        and c["grounded"]
        and c["direct"]
        and c["safe"]
        and not c["relay"]
        and (
            (c["role"] == 1 and c["actor"] > 0 and c["actor"] != c["action"])
            or c["role"] in (2, 3)
        )
    )


def states(c):
    ok = eligible(c)
    happened = ok and c["role"] == 1
    return [ok, happened, happened and c["year"] > 0]


def verify(cases):
    for j in range(0, len(cases), 1000):
        batch = cases[j : j + 1000]
        assert proof("Reconstruct", batch) == [states(c) for c in batch]
    print(len(cases), "claim checks matched Lean", flush=True)


def window(ws):
    if "TARGET" not in ws:
        return "", 0, 0, True, True
    return parts(" ".join(ws))


def isolate(ws, code):
    """Keep positions stable. Split only a later clause with its own time marker."""
    if "TARGET" not in ws or "OTHER" not in ws:
        return ws, code
    j = ws.index("TARGET")
    if j + 2 >= len(ws) or ws[j + 1].lower() not in {
        "and",
        "but",
        "then",
        "before",
        "after",
    }:
        return ws, code
    tail = ws[j + 2 :]
    if "OTHER" not in tail or any(
        x.lower() in {"or", "instead", "not", "rather"} for x in tail
    ):
        return ws, code
    following = j + 2 + tail.index("OTHER")
    if not any(j + 2 < x[3] <= following for x in code):
        return ws, code
    # Never cut away a condition, question or correction applying to the report.
    _, _, _, conditional, question = window(ws)
    if question or conditional or has(NEG + "|" + UNCLEAR + "|" + RELAY, " ".join(ws)):
        return ws, code
    shortened = []
    for row in code:
        if row[3] > j + 1:
            shortened.append([0] * 7)
        else:
            shortened.append([*row[:2], *(i if i <= j + 1 else 0 for i in row[2:])])
    return ws[: j + 1], shortened


def judge(ws, code, year, fiction=False):
    span, lo, hi, conditional, question = window(ws)
    text = " ".join(ws)
    target = ws.index("TARGET") + 1 if span else 0
    owners = [i for i, x in enumerate(code, 1) if x[1]]
    owner = owners[0] if len(owners) == 1 else 0

    def token(i):
        return ws[i - 1] if i else ""

    for slot, (role, owns, actor, action, obj, cue, alias) in enumerate(code, 1):
        subject = token(actor)
        verb = token(action).lower()
        valid = bool(target and action and owns and role in (1, 2, 3))
        local = bool(
            valid and all(lo < i <= hi for i in (actor, action, cue, obj) if i)
        )
        blocked = (
            conditional or question or has(NEG + "|" + UNCERTAIN + "|" + UNCLEAR, span)
        )
        between = ws[min(action, target) : max(action, target) - 1]
        conflict = any(
            v in {".", ";", "?", "!", "OTHER"}
            or v.lower()
            in {
                "but",
                "or",
                "then",
                "and",
                "when",
                "while",
                "because",
                "before",
                "after",
            }
            for v in between
        )
        nearest = not any(
            min(action, target) < x[3] < max(action, target) for x in code
        )
        prep = token(target - 1).lower() if target > 1 else ""
        cue_ok = (
            not cue
            or (
                cue == target - 1
                and prep in {"on", "by", "for", "at", "until", "due", "from", "around"}
            )
            or (
                fiction
                and cue == target + 1
                and token(cue).lower().startswith("minute")
            )
        )
        link = prep == "on"
        if fiction:
            link = (
                prep in ("at", "around", "about")
                or target == lo + 1
                or token(target + 1 if target < len(ws) else 0)
                .lower()
                .startswith("minute")
            )
        plausible = bool(
            subject
            and (
                subject.lower() in SUBJECT
                or (
                    subject[0].isupper()
                    and subject.lower()
                    not in {"the", "my", "this", "on", "a", "an", "what", "when"}
                )
            )
        )
        past = verb in ACTIONS | PAST or (len(verb) > 3 and verb.endswith("ed"))
        if role == 1:
            role_ok = bool(
                link
                and plausible
                and actor < action
                and past
                and not has(INTENT + "|" + DEADLINE, span)
                and not re.search(
                    r"\b(?:will|to|can|may|would|should)\s+$",
                    " ".join(ws[lo : action - 1]).lower() + " ",
                )
            )
        elif role == 2:
            role_ok = bool(
                prep in {"on", "for", "at"}
                and has(
                    INTENT
                    + r"|\b(?:scheduled|appointment|reservation|meeting|booked|plans?|planning)\b",
                    span,
                )
                and not has(DEADLINE, span)
            )
        else:
            role_ok = bool(
                prep in {"by", "on", "until"} and has(DEADLINE + r"|\bby\b", span)
            )
        hint = (
            alias
            if alias
            and alias < actor
            and token(alias)[0].isupper()
            and subject.lower() in ("she", "he", "it", "they", "her", "his", "their")
            else 0
        )
        c = {
            "key": slot,
            "owner": owner,
            "actor": actor,
            "action": action,
            "role": role,
            "year": year,
            "grounded": local,
            "direct": bool(role_ok and nearest and cue_ok and not conflict),
            "safe": bool(not blocked and "OTHER" not in span),
            "relay": bool(has(RELAY, text) or role == 7),
            "aliasHint": hint,
        }
        yield c, valid


def claim(key, ws, c, raw):
    _, scope, t, start, end, month, day, year = key
    _, lo, hi, _, _ = window(ws)
    # Recover the verbatim clause around the known marker. Truncated tokens
    # outside it never become answer evidence.
    from attach_infer import WORD
    from field_retain import mentions

    positions = []
    prev = 0
    for a, b, *_ in mentions(raw):
        positions.extend((x.start(), x.end()) for x in WORD.finditer(raw, prev, a))
        positions.append((a, b))
        prev = b
    positions.extend((x.start(), x.end()) for x in WORD.finditer(raw, prev))
    offset = positions.index((start, end)) - ws.index("TARGET")
    begin = positions[offset + lo][0]
    stop = positions[offset + hi - 1][1]
    quote = raw[begin:stop]
    assert begin <= start < end <= stop
    actor = ws[c["actor"] - 1].lower() if c["actor"] else ""
    action = stem(ws[c["action"] - 1].lower())
    return {
        "scope": scope,
        "turn": t,
        "quote": quote,
        "lo": begin,
        "hi": stop,
        "actor": actor,
        "action": action,
        "month": month,
        "day": day,
        "year": year,
        "ordinal": date(year, month, day).toordinal() if year else 0,
        "occurred": c["role"] == 1,
        "planned": c["role"] in (2, 3),
        "terms": features(quote),
        "keys": keys(quote),
        "count": 0,
    }
