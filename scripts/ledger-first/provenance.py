"""Ingest attributed statements without turning reported speech into observations."""

import re
from collections import defaultdict

from neighbor_trial import proof
from reader import digest
from support_paths import case, decide, leaf, path

NAME = r"(?:I|[A-Z][a-z]+)"
OBS = re.compile(
    rf"({NAME}) (?:personally |directly )?(?:observed|witnessed|saw|noticed|verified|measured)(?: firsthand)? that (.+)"
)
RETRACT = re.compile(
    rf"(?:[Cc]orrection: )?({NAME}) (?:retracts?|withdraws?) (?:my|her|his|their) (?:observation|statement|claim) that (.+)"
)
SIGNED = re.compile(
    rf"[Cc]orrection from ({NAME}): I (?:withdraw|retract) my (?:observation|claim|statement) that (.+)"
)
QUOTE = re.compile(
    rf'(?:(?:{NAME}) quoted )?({NAME})(?: said| wrote| stated| replied| reported)?[:,]? "(.+)"'
)
TRAIL = re.compile(rf'"(.+?)" (?:said|wrote|stated) ({NAME})')
SUMMARY = re.compile(
    rf"(?:(?:{NAME}) summarized|[Rr]ecap of|[Ss]ummary of) ({NAME})'s (?:report|account|notes|statement): (.+)"
)
REPORT = re.compile(
    rf"(?:[Aa]ccording to ({NAME}), |({NAME}) (?:said|told me|reported|wrote|stated|confirmed) that )(.+)"
)
GUARD = re.compile(
    r"\b(if|maybe|might|could|possibly|would|probably|suppose|imagine|allegedly|apparently|perhaps|or|and|unless)\b",
    re.IGNORECASE,
)
INDIRECT = re.compile(
    r"\b(according to|was told|heard|report(?:ed)?|told me|quoted|said|rumou?r|wrote)\b",
    re.IGNORECASE,
)
PERSONAL = re.compile(
    r"\b(i|me|my|mine|our|we|us|you|your|he|she|it|they|his|her|their|this|that|there|here|today|yesterday|tomorrow)\b",
    re.IGNORECASE,
)
RESERVED = {
    "we",
    "he",
    "she",
    "you",
    "it",
    "they",
    "this",
    "that",
    "the",
    "someone",
    "everyone",
    "nobody",
    "somebody",
    "who",
    "one",
    "people",
    "unknown",
    "another",
}
PUNCT = str.maketrans("“”‘’", "\"\"''")


def normalize(s):
    return " ".join(s.translate(PUNCT).split()).strip(" .!,")


SINGULAR = re.compile(r"\b(i|me|my|mine)\b", re.IGNORECASE)


def bind_speaker(claim, mode, origin):
    # Return typed fragments, so literal words cannot forge an actor token.
    if mode in {"quotation", "signed"}:
        voice = origin
    elif mode in {"observation", "correction"}:
        voice = "@speaker"
    else:
        voice = ""
    if not voice:
        return claim, claim
    tokens = SINGULAR.split(claim)
    if len(tokens) == 1:
        return claim, claim
    key = [
        ("text", s) if i % 2 == 0 else ("person", voice, s)
        for i, s in enumerate(tokens)
    ]
    return key, " ".join(tokens[::2])


def extract(text, bind=False):
    """Return mode, attributed source, proposition, eligibility for linking."""
    s = normalize(text)

    def result(mode, source="", body="", signed=False):
        name = source.casefold()
        claim = normalize(body).casefold()
        if name in RESERVED:
            name = ""
        if name == "i":
            name = "@speaker"
        key, local = (
            bind_speaker(claim, "signed" if signed else mode, name)
            if bind
            else (claim, claim)
        )
        eligible = bool(
            name
            and claim
            and not (
                GUARD.search(claim)
                or PERSONAL.search(local)
                or INDIRECT.search(claim)
                or re.search(r'["?;\n]', claim)
            )
        )
        return mode, name, key, eligible

    if not s or len(s) > 1200 or "?" in s:
        return result("unknown")
    m = QUOTE.fullmatch(s)
    if m:
        return result("quotation", m[1], m[2])
    m = TRAIL.fullmatch(s)
    if m:
        return result("quotation", m[2], m[1])
    if s.startswith('"') or re.search(
        r'\b(?:quoted|said|wrote|replied)\b[:,]?\s*"', s, re.IGNORECASE
    ):
        return result("quotation")
    m = SUMMARY.fullmatch(s)
    if m:
        return result("summary", m[1], m[2])
    if re.match(
        r"(?:in (?:short|summary)|to summarize|summary|recap|briefly|to sum up)\b",
        s,
        re.IGNORECASE,
    ):
        return result("summary")
    m = SIGNED.fullmatch(s) or RETRACT.fullmatch(s)
    if m:
        return result("correction", m[1], m[2], signed=m.re is SIGNED)
    if re.match(
        r"(?:correction\b|i (?:take it back|meant to say|was wrong)|to correct my)\b",
        s,
        re.IGNORECASE,
    ):
        return result("correction")
    m = REPORT.fullmatch(s)
    if m:
        return result("report", m[1] or m[2], m[3])
    if INDIRECT.search(s) and (
        re.search(r"\b(?:that|was told|according to|told me)\b", s, re.IGNORECASE)
        or re.match(r"^\w+ (?:heard|said|reported|wrote|quoted)\b", s, re.IGNORECASE)
    ):
        return result("report")
    m = OBS.fullmatch(s)
    if m:
        return result("observation", m[1], m[2])
    return result("unknown")


def record(scope, tick, text, bind=False):
    mode, origin, claim, safe = extract(text, bind)
    return {
        "uid": digest([scope, tick, text]),
        "scope": scope,
        "tick": tick,
        "mode": mode,
        "origin": origin,
        "claim": digest(claim) if claim else "",
        "safe": safe,
    }


def known(x):
    return bool(x["safe"] and x["uid"] and x["scope"] and x["origin"] and x["claim"])


def creates(x):
    return x["mode"] == "observation" and known(x)


def evaluate(t):
    x = t["item"]
    pool = [
        y
        for y in t["roots"]
        if creates(y)
        and y["tick"] < x["tick"]
        and y["scope"] == x["scope"]
        and y["claim"] == x["claim"]
    ]
    own = [y["uid"] for y in pool if y["origin"] == x["origin"]]
    target = own[0] if known(x) and len(own) == 1 else ""
    return [
        creates(x),
        target if x["mode"] in {"report", "quotation", "summary"} else "",
        target if x["mode"] == "correction" else "",
        creates(x) and any(y["origin"] != x["origin"] for y in pool),
    ]


def check(cases):
    for i in range(0, len(cases), 2500):
        batch = cases[i : i + 2500]
        assert proof("Provenance", batch) == [evaluate(t) for t in batch]


class Ledger:
    """One chronological record per input. Only current explicit roots are indexed."""

    def __init__(self, scope, bind=False):
        self.bind = bind
        self.scope = scope
        self.active = defaultdict(dict)
        self.events = []
        self.cases = []

    def add(self, text):
        x = record(self.scope, len(self.events) + 1, text, self.bind)
        roots = self.active.get(x["claim"], {})
        t = {"item": x, "roots": list(roots.values())}
        create, parent, retract, other = evaluate(t)
        if x["mode"] != "unknown" or roots:
            self.cases.append(t)
        if retract:
            del roots[retract]
        if create:
            self.active[x["claim"]][x["uid"]] = x
        entry = x | {
            "created": create,
            "parent": parent,
            "retract": retract,
            "independent": other,
        }
        self.events.append(entry)
        return entry

    def surviving(self, original):
        # A transcript mention never supplies a new path unless it created a root.
        original_id = original["uid"]
        key = original["claim"]
        paths = [
            path(key, leaf(y["uid"], y["origin"]))
            for y in self.active.get(key, {}).values()
        ]
        if not original["created"] or original_id in self.active.get(key, {}):
            return "unresolved"
        return decide(case(key, [leaf(original_id, original["origin"])], paths))
