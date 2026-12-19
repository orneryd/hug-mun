"""Source-local constraint extraction, independent query roles and guarded arithmetic."""

import re
from dataclasses import dataclass

from binding_rules import WHEN
from fields_ingest import stem
from neighbor_trial import proof

OCCURRED, DECIDED, SCHEDULED, DUE, REPORTED = range(1, 6)
ROLES = (
    "UNKNOWN",
    "OCCURRED_AT",
    "DECIDED_AT",
    "SCHEDULED_FOR",
    "DUE_BY",
    "REPORTED_AT",
)
REV = r"\b(?:revised|updated|extended|rescheduled|replacement|new|moved|changed)\b"
BLOCK = r"\b(?:if|unless|would|might|could|possibly|maybe|perhaps|tentative|tentatively|proposed|hypothetical|cancel\w*|withdrawn|incorrect|mistaken|not|never|either|or|around|about|approximately|instead|wrong)\b|n['’]t\b"
DEADLINE = r"\b(?:deadline|due date|cutoff)\b"
PLAN = r"\b(?:scheduled|rescheduled|booked|planned|reserved|slated)\b"
DEAD_CUE = rf"(?:{DEADLINE} (?:is |was |of |on |for |by |set for |has been (?:moved|extended) to |(?:moved|changed|extended) to )?|(?<!\w)due (?:on |by )?)$"
PLAN_CUE = rf"(?:{PLAN} (?:for |on |to )|(?:meeting|appointment|reservation) (?:is |was )?(?:on |for ))$"
STOP = {
    "a",
    "an",
    "the",
    "for",
    "to",
    "and",
    "on",
    "by",
    "of",
    "from",
    "in",
    "is",
    "was",
    "it",
    "as",
    "set",
    "with",
    "my",
    "our",
    "your",
    "his",
    "her",
    "at",
    "have",
    "has",
    "i",
    "me",
    "we",
    "when",
    "their",
    "i’m",
    "i'm",
    "how",
    "many",
    "days",
    "weeks",
    "between",
    "time",
    "before",
    "after",
    "date",
    "deadline",
    "due",
    "scheduled",
    "booked",
    "plan",
    "planned",
    "revised",
    "updated",
    "new",
    "original",
    "extended",
    "change",
    "moved",
    "rescheduled",
    "changed",
    "previous",
    "initial",
    "first",
    "second",
    "third",
    "last",
    "final",
    "next",
    "this",
    "that",
    "do",
    "did",
    "end",
    "about",
    "what",
    "will",
    "be",
    "should",
    "scheduling",
    "provide",
}
ORDERS = {"first", "second", "third", "fourth", "fifth", "last", "final"}


def words(s):
    return re.findall(r"[a-z0-9]+(?:['’][a-z]+)?", s.casefold())


def tokens(s):
    return {stem(w) for w in words(s) if w not in STOP and w not in ("target", "other")}


@dataclass(frozen=True)
class Claim:
    uid: int
    turn: int
    value: int
    role: int
    topic: str
    description: frozenset
    qualifiers: frozenset
    order: str
    revision: bool


@dataclass(frozen=True)
class Ask:
    role: int
    terms: frozenset
    order: str
    revision: bool
    original: bool = False


def classify(text, hint="unknown", *, primary=False):
    text = text.lower()
    if re.search(r"\b(?:if|not|might|maybe|would|could|or)\b", text):
        return Ask(0, frozenset(), "", False)
    due = bool(re.search(DEADLINE + r"|\bdue(?: by| on)?\b", text))
    plan = bool(re.search(PLAN, text))
    report = bool(
        re.search(r"\b(?:reported|received the report|filed the report)\b", text)
    )
    actual = bool(
        re.search(
            r"\b(?:happened|attended|actually|completed|occurred|finished|went)\b", text
        )
    )
    role = WHEN.get(hint, 0)
    if sum((due, plan, report, actual)) > 1:
        role = 0
    elif report:
        role = REPORTED
    elif due:
        role = DUE
    elif actual:
        role = OCCURRED
    elif plan and role != DECIDED:
        role = SCHEDULED
    elif role in (DUE, SCHEDULED):
        role = 0
    orders = set(words(text)) & ORDERS
    return Ask(
        role,
        frozenset(tokens(text)),
        next(iter(orders)) if len(orders) == 1 else "",
        bool(re.search(REV, text)),
        not primary and "original" in words(text),
    )


def read_claim(ws, uid, turn, value, *, primary=False):
    if ws.count("TARGET") != 1:
        return None
    j = ws.index("TARGET")
    start = max(
        (k + 1 for k, w in enumerate(ws[:j]) if w in (".", ";", "?", "!")), default=0
    )
    stop = next(
        (k for k in range(j + 1, len(ws)) if ws[k] in (".", ";", "?", "!")), len(ws)
    )
    pre = " ".join(ws[start:j]).lower()
    post = " ".join(ws[j + 1 : stop]).lower()
    # Preserve the pre-audit branch only to reproduce the frozen primary comparison.
    if not primary and (
        re.search(
            r"\b(?:want(?:s|ed)?|hope(?:s|d)?|wish(?:es|ed)?|request(?:s|ed)?|propos(?:e|es|ed|ing)|suggest(?:ed|s)?|pending|considering)\b",
            pre,
        )
        or re.search(
            r"\b(?:pending|unconfirmed|subject to approval|tentative|proposed)\b", post
        )
    ):
        return None
    if "other" in pre:
        parts = re.split(r", with |, and | and |, but ", pre)
        if len(parts) < 2 or "other" in parts[-1]:
            return None
        pre = parts[-1]
    if "other" in post:
        post = re.split(r", with |, and | and |, but ", post)[0]
    if re.search(BLOCK, pre) or re.search(
        r"^(?:is|are|has|do|can|what|when|will|how|should|did|does)\b", pre
    ):
        return None
    if re.search(
        r"\b(?:cancel\w*|withdrawn|wrong|incorrect|unless|if|or|other)\b", post
    ) or (
        stop < len(ws)
        and ws[stop] == "?"
        and not re.search(r", (?:how|what|can|do|is)\b", post)
    ):
        return None
    if re.search(
        r"\b(?:want|need|wish|hope|trying|propose|intend)(?:ing)? to (?:set|move|reschedule|change|extend|book|schedule)\b",
        pre,
    ):
        return None
    cue = re.search(DEAD_CUE, pre + " ")
    role = DUE
    if not cue:
        cue = re.search(PLAN_CUE, pre + " ")
        role = SCHEDULED
    booked = None
    if not cue:
        booked = re.search(
            r"\b(?:booked|scheduled|rescheduled|reserved) ((?:[a-z]+ ){1,5})for $",
            pre + " ",
        )
        if not booked or re.search(r"\b(?:and|or|but|after|before|not)\b", booked[1]):
            return None
        cue = booked
    before = pre[: cue.start()].strip()
    if re.search(r"\b(?:might|can|should|will|could|to)$", before):
        return None
    # Associate the closest noun phrase with the constraint, not every term in the turn.
    suffix = re.match(r"^(?:, )?for (.+)", post)
    if booked:
        noun = booked[1]
    elif suffix:
        noun = re.split(r",| - | and | which | but | to ", suffix[1])[0]
    else:
        noun = re.split(
            r"\b(?:the|my|our|your|his|her|a|an|new|updated|revised|extended|for|to|and|with|have|has)\b|,",
            before,
        )[-1]
    core = [w for w in words(noun) if w not in STOP]
    topic = stem(core[-1]) if core else ""
    positions = set(words(noun)) & ORDERS
    if len(positions) > 1:
        return None
    # A purpose clause can disambiguate a question, never establish an occurrence.
    purpose = re.search(r"\b(?:to accommodate|to allow for|for|to cover) (.+)", post)
    desc = tokens(noun)
    if purpose:
        desc |= tokens(purpose[1])
    if not topic:
        return None
    return Claim(
        uid,
        turn,
        value,
        role,
        topic,
        frozenset(desc),
        frozenset(stem(w) for w in core[:-1]),
        next(iter(positions), ""),
        bool(re.search(REV, " ".join(pre.split()[-9:]))),
    )


def supports(q, c):
    return bool(
        c
        and c.role == q.role
        and q.terms
        and q.terms <= c.description
        and (not q.order or q.order == c.order)
        and (not q.revision or c.revision)
        and (not q.original or not c.revision)
    )


def history(claims):
    """Require one compatible live predecessor, never infer a revision from date order."""
    live = {}
    parents = {}
    for c in sorted(claims, key=lambda x: (x.turn, x.uid)):
        if c.revision:
            prior = [
                p
                for p in live.values()
                if p.role == c.role
                and p.topic == c.topic
                and (not p.order or not c.order or p.order == c.order)
                and (
                    not p.qualifiers or not c.qualifiers or p.qualifiers == c.qualifiers
                )
            ]
            if (
                len(prior) == 1
                and prior[0].turn < c.turn
                and prior[0].value
                and c.value
                and prior[0].value != c.value
            ):
                p = prior[0]
                parents[c.uid] = p.uid
                del live[p.uid]
        live[c.uid] = c
    return parents


def ready(f, cut):
    return bool(
        f["scope"]
        and f["slot"] > 0
        and 1 <= f["role"] <= 5
        and f["role"] == f["requested"]
        and f["value"] > 0
        and f["since"] <= cut
        and f["supported"]
        and f["unique"]
    )


def evaluate(r):
    a, b = r["a"], r["b"]
    ok = [ready(f, r["cut"]) for f in (a, b)]
    revision = (
        a["slot"] == r["parent"]
        and b["slot"] == r["child"]
        and a["since"] < b["since"]
        and a["role"] == b["role"]
        and b["role"] in (SCHEDULED, DUE)
        and r["sameSubject"]
    )
    good = (
        all(ok)
        and a["scope"] == b["scope"]
        and a["slot"] != b["slot"]
        and r["duration"]
        and (not r["revision"] or revision)
    )
    return [*ok, abs(b["value"] - a["value"]) if good else None]


def verify(rows):
    for i in range(0, len(rows), 500):
        batch = rows[i : i + 500]
        assert proof("FactTimes", batch) == [evaluate(r) for r in batch]
    print(len(rows), "typed requests matched Lean", flush=True)
