"""Treat topic links as candidates, and keep temporal evidence on one mention."""

from itertools import combinations

from frame_infer import tokens
from neighbor_trial import proof


def anchor(words, fields, speaker):
    # The tokenizers can split the possessive suffix into a separate s.
    found = set()
    for key in ("theme", "person"):
        if not fields.get(key):
            continue
        i = min(fields[key]) - 1
        if i < 1:
            continue
        prev = words[i - 1].replace("’", "'")
        if prev.casefold() == "my":
            found.add(speaker)
        elif prev.endswith("'s") and prev[0].isupper():
            found.add(prev[:-2].casefold())
        elif prev == "s" and i >= 2 and words[i - 2].istitle():
            found.add(words[i - 2].casefold())
    return next(iter(found)) if len(found) == 1 else ""


def query(role, owner, items, arm):
    return {
        "role": role,
        "owner": owner,
        "items": items,
        "scopeOwner": arm in ("owner", "both"),
        "cautious": arm == "both",
    }


def related(q, item):
    return not q["scopeOwner"] or not q["owner"] or item["owner"] in (0, q["owner"])


def choose(q):
    role = q["role"]
    candidates = [
        m
        for m in q["items"]
        if related(q, m) and (role in m["roles"] or (q["cautious"] and m["uncertain"]))
    ]
    uid = 0
    if len(candidates) == 1:
        m = candidates[0]
        if (
            role
            and m["roles"].count(role) == 1
            and (not q["scopeOwner"] or not q["owner"] or m["owner"] == q["owner"])
        ):
            uid = m["uid"]
    return [[m["uid"] for m in candidates], uid]


def verify(rows):
    for i in range(0, len(rows), 400):
        group = rows[i : i + 400]
        assert proof("StageOwner", group) == list(map(choose, group))
    print(len(rows), "stage and owner choices matched Lean", flush=True)


# Text templates. The input registry is explicit only where indicated.
PLAN = ("mara", "was booked for", 8)
DONE = ("mara", "was repaired on", 6)
OTHER = ("jo", "was repaired on", 7)
CASES = {
    "distinct": [PLAN, DONE, OTHER],
    "other-only": [PLAN, OTHER],
    "same": [PLAN, DONE],
    "shared-known": [PLAN, OTHER],
    "shared-hidden": [PLAN, OTHER],
    "transfer": [PLAN, OTHER],
    "repeated": [PLAN, DONE, ("mara", "was repaired on", 9)],
    "plan": [PLAN],
    "cancel": [PLAN, ("mara", "was cancelled on", 5)],
    "unclear": [PLAN, DONE, ("mara", "might have been repaired on", 9)],
}


def read(text, speaker, registry, uid):
    words = tokens(text)
    who = anchor(words, {"theme": [words.index("bike") + 1]}, speaker)
    roles = (
        [1] if "was repaired on" in text else [3] if "was booked for" in text else []
    )
    return {
        "uid": uid,
        "owner": registry.get(who, 0),
        "roles": roles,
        "uncertain": not roles,
    }


def controls(checks):
    rows = []
    twin = {}
    for case, events in CASES.items():
        for form in ("relative", "explicit"):
            registry = {"mara": 1, "jo": 2}
            question = "When was Mara's bike repaired?"
            ask = read(question, "", registry, 0)["owner"]
            items = []
            for i, (speaker, predicate, day) in enumerate(events, 1):
                if case in ("transfer", "shared-known") and i == 2:
                    # A supplied ownership link at the second turn. Earlier
                    # records and the original asset reference stay fixed.
                    registry["jo"] = 1
                    if case == "transfer":
                        del registry["mara"]
                subject = "My" if form == "relative" else speaker.title() + "'s"
                text = f"{subject} bike {predicate} March {day}."
                items.append(read(text, speaker, registry, i))
            if case == "other-only":
                twin[form] = (ask, items)
            if case == "shared-hidden":
                assert twin[form] == (ask, items)
            for arm in ("prior", "stage", "owner", "both"):
                q = query(1, ask, items, arm)
                checks.append(q)
                _, uid = choose(q)
                if arm == "prior" and len(items) != 1:
                    uid = 0
                groups = [m["owner"] if q["scopeOwner"] else 0 for m in items]
                pairs = [
                    f"{a + 1}-{b + 1}"
                    for a, b in combinations(range(len(groups)), 2)
                    if groups[a] == groups[b]
                ]
                rows.append(
                    {
                        "case": case,
                        "form": form,
                        "arm": arm,
                        "pairs": " ".join(pairs),
                        "answer": uid,
                    }
                )
    return rows
