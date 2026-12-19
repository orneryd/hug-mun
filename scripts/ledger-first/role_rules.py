"""Relation projections over a single dated mention. Inputs are untrusted word pointers."""

import json

from hint_luna import parse
from role_extract import KINDS

CLASS = ("U", "O", "O", "O", "P", "D", "N", "U")
OBSERVED = {1, 2, 3}
BLOCK = {
    "if",
    "would",
    "should",
    "could",
    "may",
    "might",
    "will",
    "must",
    "shall",
    "possibly",
    "maybe",
    "perhaps",
    "unless",
    "not",
    "never",
    "no",
    "didn't",
    "hasn't",
    "haven't",
    "wasn't",
    "weren't",
    "don't",
    "won't",
    "can't",
    "couldn't",
    "planned",
    "future",
    "hopefully",
    "expect",
    "expected",
    "intend",
    "aiming",
    "hope",
    "want",
    "proposed",
    "pending",
}
DEADLINE = {
    "due",
    "deadline",
    "deadlines",
    "cutoff",
    "latest",
    "must",
    "required",
    "until",
    "by",
}
PLAN = {
    "will",
    "planned",
    "plan",
    "intend",
    "expected",
    "upcoming",
    "scheduled",
    "scheduling",
    "plans",
    "going",
    "aiming",
    "target",
    "hoping",
    "want",
    "propose",
    "proposed",
    "set",
    "rescheduled",
    "moved",
    "booked",
    "for",
    "to",
}
NEG = {
    "never",
    "no",
    "didn't",
    "hasn't",
    "haven't",
    "wasn't",
    "weren't",
    "don't",
    "won't",
    "can't",
    "couldn't",
    "not",
    "cancelled",
    "canceled",
    "withdrawn",
    "replaced",
    "rescheduled",
    "moved",
    "from",
    "changed",
    "postponed",
}
PAST = {
    "sent",
    "left",
    "got",
    "met",
    "made",
    "won",
    "took",
    "paid",
    "went",
    "saw",
    "began",
    "ran",
    "done",
    "wrote",
    "gave",
    "had",
    "received",
    "sold",
    "bought",
    "read",
    "came",
    "was",
    "were",
    "did",
    "spent",
    "became",
    "found",
    "put",
    "built",
    "held",
    "chose",
    "lost",
    "spoke",
    "broke",
    "brought",
    "grew",
    "flew",
    "set",
}


def decode(req, code):
    if not code:
        return {}
    keys = req["text"]["format"]["schema"]["properties"]
    item = {k: int(v) for k, v in zip(keys, code.split("|"), strict=True)}
    if parse(req, json.dumps(item)) != item:
        raise ValueError("invalid pointers")
    return item


def claims(obj):
    for suffix in ("", "2"):
        yield {
            k: obj.get(k + suffix, 0)
            for k in ("status", "event", "action", "cue", "link")
        }


def word(words, i):
    return words[i - 1] if i else ""


def facts(words, x):
    """Compute lexical predicates. A date link must be local and cannot cross another date."""
    t = words.index("TARGET")
    ws = [w.lower().replace("’", "'") for w in words]
    a, c, l = (x[k] - 1 for k in ("action", "cue", "link"))

    def span(i):
        return ws[min(i, t) : max(i, t) + 1] if i >= 0 else []

    def connected(i):
        return (
            i >= 0
            and abs(t - i) <= 14
            and not set(span(i)).intersection({".", ";", "?", "!", "other"})
        )

    def left():
        i = t
        while i and ws[i - 1] not in (".", ";", "?", "!"):
            i -= 1
        return i

    def right():
        i = t + 1
        while i < len(ws) and ws[i] not in (".", ";", "?", "!"):
            i += 1
        return i

    start, stop = left(), right()
    context = set(ws[start:stop])
    local = set(span(c))
    if c >= 0:
        local.update(ws[max(start, min(t, c) - 4) : min(t, c)])
    marker = set(ws[max(start, t - 2) : min(stop, t + 2)])
    cue = ws[c] if c >= 0 else ""
    affirmative = cue.endswith("ed") or cue in PAST
    shared = "and" in local and cue in ("completed", "finished", "delivered") and c < t
    veto = bool(
        local & BLOCK
        or "if" in context
        or ws[stop : stop + 1] == ["?"]
        or (marker & DEADLINE and not shared)
        or "by" in ws[max(start, t - 2) : t]
    )
    licensed = {
        1: affirmative,
        2: affirmative,
        3: affirmative,
        4: cue in PLAN,
        5: cue in DEADLINE,
        6: cue in NEG,
        7: affirmative and "by" in local,
    }
    link_ok = connected(l) and abs(t - l) <= 5 if l >= 0 else abs(t - c) <= 2
    return {
        "kind": x["status"],
        "anchored": bool(x["event"] and x["action"] and connected(c) and link_ok),
        "localAction": connected(a),
        "support": licensed.get(x["status"], False),
        "veto": veto,
    }


def decision(f):
    k = f["kind"]
    if not f["anchored"] or not f["support"] or not 1 <= k <= 7:
        return 0
    if k in OBSERVED and (not f["localAction"] or f["veto"]):
        return 0
    return k


def note(words, x):
    if not x["status"]:
        return ""
    return " ".join(
        ["status=" + CLASS[x["status"]], "role=" + KINDS[x["status"]]]
        + [
            k + "=" + word(words, x[k])
            for k in ("event", "action", "cue", "link")
            if x[k]
        ]
    )


def project(words, obj):
    out = []
    for slot, x in enumerate(claims(obj)):
        f = facts(words, x)
        approved = decision(f)
        out.append(
            {
                "slot": slot,
                "facts": f,
                "accepted": approved,
                "source": x,
                "raw": note(words, x),
                "validated": note(words, x | {"status": approved}),
            }
        )
    return out
