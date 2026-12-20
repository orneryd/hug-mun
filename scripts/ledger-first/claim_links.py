"""Keep date relationships local to the predicate that supports them."""

import re

from claim_links_luna import ROLES
from contradiction import canon
from fact_times import BLOCK, DECIDED, DUE, OCCURRED, REPORTED, SCHEDULED
from neighbor_trial import proof
from qualified_rules import PAST

PLAN = r"\b(?:scheduled|booked|arranged|planned|reserved|slated|set for|appointment|reservation|upcoming)\b"
DECIDE = r"\b(?:decided|agreed|chose|confirmed|approved|committed|resolved)\b"
REPORT = r"\b(?:reported|recorded|announced|filed|notified|told)\b"
LIMIT = r"\b(?:due|deadline|cutoff|by)\b"
RISK = r"\b(?:intend|hope|want|need|expect|plan|wish|propose|request|ask|try|aim|suggest|consider)(?:s|ed|ing)?\b|\b(?:will|shall|going to|supposed to|had to|should|pending|whether|subject to|did not|didn't|hasn't|haven't|wasn't)\b|n['’]t\b"


def wanted(g):
    return g["asked"] or (g["proposed"] if g["questionPass"] else 0)


def valid(e):
    return 1 <= e["claim"] <= 5 and all(
        e[k] for k in ("stated", "anchored", "cue", "aligned")
    )


def supplement(g):
    role = wanted(g)
    count = sum(valid(e) and e["claim"] == role for e in g["links"])
    return bool(
        not g["prior"]
        and all(g[k] for k in ("safe", "identity", "unique", "full"))
        and g["oldRole"] in (0, role)
        and (
            (g["sourcePass"] and count == 1)
            or (
                g["questionPass"]
                and not g["asked"]
                and g["oldRole"] == role
                and 1 <= role <= 5
            )
        )
    )


def check(g):
    add = supplement(g)
    return [wanted(g), add, g["prior"] or add, list(map(valid, g["links"]))]


def verify(gates, fields):
    for i in range(0, max(len(gates), len(fields)), 400):
        a, b = gates[i : i + 400], fields[i : i + 400]
        assert proof("ClaimLinks", {"gates": a, "fields": b}) == [
            list(map(check, a)),
            [x or y for x, y in b],
        ]
    print(
        len(gates),
        "claim decisions and",
        len(fields),
        "checked fields matched Lean",
        flush=True,
    )


def within(c):
    return all(c["lo"] <= c[k] <= c["hi"] for k in ("action", "predicate")) and (
        not c["cue"] or c["lo"] <= c["cue"] <= c["hi"]
    )


def question(words, c, action):
    if (
        not c
        or not c["lo"]
        or not within(c)
        or not action
        or canon(words[c["action"] - 1]) != action
    ):
        return 0
    phrase = " ".join(words[c["lo"] - 1 : c["hi"]]).casefold()
    role = ROLES.index(c["role"])
    if re.search(BLOCK, phrase):
        return 0
    if role == OCCURRED:
        if re.search(f"{RISK}|{PLAN}|{LIMIT}|{DECIDE}|{REPORT}", phrase):
            return 0
        return (
            role
            if re.search(r"\b(?:did|actual|actually|" + PAST + r")\b", phrase)
            else 0
        )
    pattern = {DECIDED: DECIDE, SCHEDULED: PLAN, DUE: LIMIT, REPORTED: REPORT}.get(role)
    return role if pattern and re.search(pattern, phrase) else 0


def cue_ok(role, verb, pred, left):
    if role == DUE:
        return bool(
            re.search(
                r"\b(?:by|due(?: on)?|(?:deadline|cutoff)(?: is| was| on| of)?)$", left
            )
        )
    if role == SCHEDULED:
        return bool(
            re.search(PLAN, left) and re.search(r"\b(?:for|on|at|is|was)$", left)
        )
    if not re.search(r"\b(?:on|at)$", left):
        return False
    if role == DECIDED:
        return bool(re.fullmatch(DECIDE, pred))
    if role == REPORTED:
        return bool(re.fullmatch(REPORT, pred))
    return bool(
        role == OCCURRED
        and re.fullmatch(PAST, verb)
        and canon(verb) == canon(pred)
        and not re.search(f"{RISK}|{PLAN}|{LIMIT}|{DECIDE}|{REPORT}", left)
    )


def link(words, c, action):
    role = ROLES.index(c["role"])
    result = {
        "claim": role,
        "stated": c["state"] == "stated",
        "anchored": False,
        "cue": False,
        "aligned": False,
    }
    target = words.index("TARGET") + 1
    if not 1 <= c["lo"] <= target <= c["hi"] <= len(words) or not within(c):
        return result
    verb = words[c["action"] - 1].casefold()
    pred = words[c["predicate"] - 1].casefold()
    result["aligned"] = bool(action and canon(verb) == action)
    issue, left = clause_check(words, c, target)
    if issue:
        return result
    result["anchored"] = True
    result["cue"] = bool(
        target - 3 <= c["cue"] < target
        and c["cue"] > 0
        and words[c["cue"] - 1].casefold()
        in {"by", "due", "deadline", "cutoff", "on", "for", "at", "is", "was"}
        and cue_ok(role, verb, pred, left)
    )
    return result


def clause_check(words, c, target):
    start = max([0] + [i for i, t in enumerate(words[: target - 1], 1) if t in ".!?;"])
    end = next((j for j in range(target, len(words)) if words[j] in ".!?;"), len(words))
    clause = " ".join(words[start:end]).casefold()
    if not (
        start < c["lo"]
        and c["hi"] <= end + 1
        and c["action"] < target
        and c["predicate"] < target
    ):
        return "crosses_boundary", ""
    if "other" in clause.split():
        return "other_date_or_word", ""
    if re.search(BLOCK, clause) or re.search(
        r"\b(?:unless|pending|whether|subject to|hypothetically|reportedly)\b|n['’]t\b",
        clause,
    ):
        return "blocked", ""
    if (
        end < len(words)
        and words[end] == "?"
        and not re.search(
            r", (?:so |and )?(?:what|how|can|do|should|is|was)\b",
            " ".join(words[target:end]).casefold(),
        )
    ):
        return "trailing_question", ""
    left = " ".join(words[start : target - 1]).casefold()
    if re.search(r"^(?:did|can|will|could|was|when|how|what|should|is|has)\b", left):
        return "leading_question", ""
    # A later coordinated activity can own the date.
    if any(
        t.casefold() in {"and", "but", "then", ";"}
        for t in words[c["action"] : target - 1]
    ):
        return "coordination", ""
    return "", left
