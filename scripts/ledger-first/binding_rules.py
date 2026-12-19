"""Decompose saved pointers. Only source-bound assertions can supply elapsed time."""

from fields_ingest import stem
from independent_gate import features
from question_audit import valid
from reconstruct_rules import eligible, window
from whole_question import PRONOUNS

GROUPS = {
    "pay": "pay paid paying payment",
    "invite": "invite invited inviting invitation",
    "finish": "finish finished finishing complete completed completion completing",
    "start": "began begin beginning start started starting",
    "register": "register registered registering registration",
    "book": "book booked booking",
    "schedule": "schedule scheduled scheduling",
    "observe": "see saw seen observed witnessed",
    "buy": "buy bought buying",
    "send": "send sent sending",
    "go": "go went going",
    "repair": "repair repaired repairing fix fixed fixing",
    "write": "write wrote writing",
    "take": "take took taking",
    "get": "get got getting",
}
VERBS = {w: k for k, words in GROUPS.items() for w in words.split()}
DECISIONS = {"book", "register", "schedule", "decid", "plan", "cancel", "reschedul"}
ROLE = {
    "pay": "payer",
    "invite": "inviter",
    "host": "host",
    "organ": "organizer",
    "attend": "attendee",
    "observ": "witness",
    "observe": "witness",
    "report": "reporter",
    "register": "registrant",
    "receiv": "recipient",
}
PASSIVE = {"pay": "payee", "invite": "invitee"}
WHEN = {
    "occurrence": 1,
    "completion": 1,
    "preparation": 1,
    "start": 1,
    "decision": 2,
    "cancellation": 2,
    "schedule": 3,
    "deadline": 4,
}
IGNORED = {
    "my",
    "me",
    "our",
    "us",
    "your",
    "you",
    "their",
    "this",
    "that",
    "it",
    "them",
    "we",
    "i",
    "a",
    "the",
    "an",
    "and",
    "was",
    "were",
    "have",
    "has",
    "on",
    "at",
    "of",
    "is",
    "by",
    "for",
    "to",
    "target",
    "other",
    "when",
    "then",
    "what",
    "which",
    "how",
    "first",
    "last",
    "final",
} | PRONOUNS
ORD = {"first", "second", "third", "last", "final", "earliest", "latest"}
ARMS = (
    "pooled",
    "strict",
    "no_actor",
    "no_role",
    "no_action",
    "no_object",
    "no_time",
    "compatible",
)


def token(ws, i):
    return ws[i - 1].casefold() if i else ""


def action(w):
    return "" if w in IGNORED or not w.isalpha() else VERBS.get(w, stem(w))


CONTRACTIONS = {
    "i'm": "speaker",
    "i've": "speaker",
    "i'll": "speaker",
    "i'd": "speaker",
    "we're": "group",
    "we've": "group",
    "we'll": "group",
    "we'd": "group",
}


def participant(ws, i, j, contractions=False):
    if not i or not j or i == j:
        return "", ""
    w = token(ws, i)
    who = {"i": "speaker", "we": "group"}.get(w, "")
    if contractions:
        who = CONTRACTIONS.get(w.replace("’", "'"), who)
    if not who and w not in IGNORED and ws[i - 1].istitle() and w.isalpha():
        who = w
    verb = action(token(ws, j))
    if not verb:
        return who, ""
    passive = (
        j > 1
        and token(ws, j - 1) in {"was", "were", "been", "is", "are", "be"}
        and not token(ws, j).endswith("ing")
    )
    if i > j and token(ws, i - 1) != "by":
        return who, PASSIVE.get(verb, "")
    if passive and i < j:
        return who, PASSIVE.get(verb, "")
    return who, ROLE.get(verb, "agent")


def ordinal(words):
    found = {w.casefold() for w in words} & ORD
    return next(iter(found)) if len(found) == 1 else "ambiguous" if found else ""


def query(ws, r, contractions=False):
    if not valid(r):
        return None
    i, j = r["actor"], r["action"]
    who, role = participant(ws, i, j, contractions)
    verb = action(token(ws, j))
    span = ws[r["lo"] - 1 : r["hi"]]
    objs = sorted(
        {
            stem(w)
            for k, w in enumerate(span, r["lo"])
            if k not in (i, j) and w.isalnum() and w.casefold() not in IGNORED | ORD
        }
    )
    role_time = WHEN.get(r["role"], 0)
    if role_time == 1 and verb in DECISIONS:
        role_time = 2
    if ordinal(span) == "ambiguous":
        return None
    return {
        "who": who,
        "wanted": role,
        "verb": verb,
        "objects": objs,
        "kind": role_time,
        "ordinal": token(ws, r["ordinal"]) or ordinal(span),
    }, features(" ".join(span))


def source(ws, c, obj, contractions=False):
    span, lo, hi, _, _ = window(ws)
    i, j = c["actor"], c["action"]
    who, role = participant(ws, i, j, contractions)
    verb = action(token(ws, j))
    head = token(ws, obj)
    if (
        obj in (i, j)
        or head in IGNORED | ORD
        or not head.isalnum()
        or not lo < obj <= hi
    ):
        head = ""
    t = ws.index("TARGET")
    prep = ws[t - 1].casefold() if t else ""
    kind = {1: 1, 2: 3, 3: 4}.get(c["role"], 0)
    if verb in DECISIONS and kind == 1:
        # "registered for X on Friday" leaves the registration day unresolved.
        link = [v.casefold() for v in ws[j:t]]
        if prep == "for":
            kind = 3
        elif verb == "register" and "for" in link:
            kind = 0
        else:
            kind = 2
    if kind == 1 and prep in ("for", "by", "until"):
        kind = 0
    # The shared guard blocks even a dated act of booking. Independently
    # recognize only a complete "On TARGET subject booked object" clause.
    explicit_booking = (
        kind == 2
        and token(ws, j) in {"booked", "scheduled"}
        and prep == "on"
        and t == lo + 1
        and i == t + 2
        and j == i + 1
        and obj == j + 1
        and all(w in ".!" for w in ws[obj:hi])
        and bool(who)
        and c["owner"] == c["key"]
        and c["safe"]
        and c["grounded"]
        and not c["relay"]
    )
    auxiliary = token(ws, i).replace("’", "'")
    safe = (
        (not contractions or auxiliary not in CONTRACTIONS or auxiliary.endswith("'ve"))
        and (eligible(c) or explicit_booking)
        and bool(head)
        and kind in (1, 2)
        and c["role"] == 1
        and lo < i < j <= hi
    )
    return (
        {
            "actor": who,
            "role": role,
            "action": verb,
            "head": stem(head) if head else "",
            "timeRole": kind,
            "position": ordinal(ws[lo:hi]),
        },
        features(span),
        safe,
    )


def checks(t):
    def eq(a, b):
        return bool(t[a] and t[a] == t[b])

    return {
        "actor": eq("who", "actor"),
        "role": eq("wanted", "role"),
        "action": eq("verb", "action"),
        "object": bool(t["head"] and t["head"] in t["objects"]),
        "time": eq("kind", "timeRole"),
        "order": not t["ordinal"] or eq("ordinal", "position"),
    }


def permits(arm, t, g):
    if arm == "pooled":
        return True
    if arm == "compatible":
        # Missing participant or time remains provisional. Never used to verify.
        return (
            g["action"]
            and g["object"]
            and g["order"]
            and all(
                g[k] or not t[a] or not t[b]
                for k, a, b in [
                    ("actor", "who", "actor"),
                    ("role", "wanted", "role"),
                    ("time", "kind", "timeRole"),
                ]
            )
        )
    return all(v or arm == "no_" + k for k, v in g.items())


def usable(p):
    return bool(
        all(checks(p["test"]).values())
        and p["safe"]
        and p["count"] == 1
        and p["slot"] > 0
        and p["slot"] == p["owner"]
        and p["day"] > 0
        and p["test"]["timeRole"] in (1, 2)
    )


def elapsed(pair):
    a, b = pair["a"], pair["b"]
    if (
        usable(a)
        and usable(b)
        and a["scope"] == b["scope"]
        and a["slot"] != b["slot"]
        and pair["path"]
        and a["day"] < b["day"]
    ):
        return b["day"] - a["day"]
    return 0


def rank(q, items, tests):
    pools = {arm: [] for arm in ARMS}
    if q is None:
        return pools
    wanted, terms = q
    for x in items:
        t = wanted | x["fields"]
        g = checks(t)
        tests.append(t)
        hits = terms & x["terms"]
        # Same score before any filtering. A single generic action is weak evidence.
        if not hits or (len(hits) == 1 and hits == {stem(t["verb"])}):
            continue
        points = sum(1 + (len(h) >= 7) for h in hits)
        for arm in ARMS:
            if permits(arm, t, g):
                pools[arm].append((points, x, t))
    return pools


def select(pool):
    if not pool:
        return None
    best = max(s for s, _, _ in pool)
    winners = [(x, t) for s, x, t in pool if s == best]
    if len(winners) != 1:
        return None
    x, t = winners[0]
    # A lower-scoring full competitor still blocks promotion.
    count = sum(all(checks(z).values()) for _, _, z in pool)
    return x, {
        "test": t,
        "scope": x["scope"],
        "slot": x["uid"],
        "owner": x["owner"],
        "count": count,
        "safe": x["safe"],
        "day": x["ordinal"],
    }
