"""Find possible earlier sources. Neither similarity nor a link verifies a claim."""

import re
from dataclasses import dataclass

from threads import RECAP, RELAY
from timeline_axes import keywords
from witness import vector

EDIT = re.compile(
    r"\b(?:correction|correcting|I retract|withdraw|instead|I was wrong|rescheduled|I meant|actually)\b",
    re.IGNORECASE,
)
COPY = re.compile(
    r"\b(?:according to|the earlier report says|as (?:previously )?reported|as quoted|in the words of|the earlier note reads|I was told|the message said|as (?:you|they) wrote|quoted from|copied from|the report read)\b",
    re.IGNORECASE,
)
FIRST = re.compile(
    r"\b(?:I (?:also |independently )?(?:saw|observed|noticed|witnessed|heard|measured|checked)|my own (?:observation|reading)|in my case|I can confirm)\b",
    re.IGNORECASE,
)
QUOTE = re.compile(r'["“]([^"”]{8,})["”]')
ATOM = re.compile(r"\b[a-z]*\d+(?:[:./-]\d+)*(?:[a-z]*)\b", re.IGNORECASE)
NEG = re.compile(r"\b(?:no|never|not|without)\b|n['’]t\b", re.IGNORECASE)
REF = re.compile(r"\br\d{2}\b", re.IGNORECASE)
WRAPPER = re.compile(
    r"^(?:in summary|recap|summary|to sum up|according to the (?:earlier )?report|the earlier note reads|the earlier report says|only repeating|i.m relaying|i am only repeating|as previously reported|as reported|the message said|they said|i was told|quoting)\s*[:,.-]?\s*",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Claim:
    role: str
    focus: str
    own: bool


def parse(text):
    s = text.strip()
    quote = QUOTE.search(s)
    external = QUOTE.sub("", s)
    direct = bool(FIRST.search(external))
    edit = bool(EDIT.search(external))
    recap = bool(
        RECAP.search(external) or re.search(r"\bsummary\s*:", external, re.IGNORECASE)
    )
    hearsay = bool(RELAY.search(external) or COPY.search(external))
    if quote and (
        recap
        or hearsay
        or re.search(r"\b(?:said|wrote|stated)\b", external, re.IGNORECASE)
    ):
        # A quote may be embedded in another claim. Keep the whole record.
        return Claim("mixed" if direct or edit else "quote", quote[1], True)
    if edit:
        return Claim("change", s, True)
    if direct:
        return Claim("firsthand", s, True)
    if hearsay or recap:
        focus = WRAPPER.sub("", s)
        return Claim("summary" if recap else "relay", focus, False)
    return Claim("unmarked", s, True)


def signals(text):
    terms = set(keywords(text))
    numbers = {x.lower() for x in ATOM.findall(text)}
    return terms, numbers, bool(NEG.search(text))


def score(a, b):
    common = len(a[0] & b[0])
    return 2 * common / max(1, len(a[0]) + len(b[0]))


def admit(claim, prior):
    if claim.role not in {"quote", "mixed", "relay", "summary"}:
        return None
    target = signals(claim.focus)
    valid = []
    for key, text in prior.items():
        source = signals(text)
        if not target[1] <= source[1] or target[2] != source[2]:
            continue
        common = len(target[0] & source[0])
        literal = claim.focus.casefold().strip(" .") in text.casefold()
        if common >= 3 and (literal or score(target, source) >= 0.42):
            valid.append(key)
    return valid[0] if len(valid) == 1 else None


def probe(execute, history, text, turn, parser=parse):
    """The inference path sees only preceding texts and the current message."""
    claim = parser(text)
    signal = signals(claim.focus)
    before = {k: t for k, (n, t) in history.items() if n < turn}
    scored = sorted(
        ((score(signal, signals(t)), k) for k, t in before.items()), reverse=True
    )
    plausible = [k for sc, k in scored if sc > 0]
    live = []
    flat = guided = None
    if plausible:
        current = "incoming"
        docs = [
            {"ID": k, "Text": t, "Turn": n, "Vector": vector(t)}
            for k, (n, t) in history.items()
            if n < turn
        ]
        docs.append({"ID": current, "Text": text, "Turn": turn, "Vector": vector(text)})
        assert sum(16 + len(x["Text"]) for x in docs) <= 16000 and len(docs) <= 100
        links = [[current, k] for k in plausible]
        result = execute(
            {
                "Reports": docs,
                "Query": claim.focus,
                "Cut": turn,
                "Links": links,
                "Inspect": True,
                "Vector": vector(claim.focus),
            }
        )
        live = result.get("Live") or []
        assert live == links
        flat = next((k for k in result["Flat"] if k in plausible), None)
        joint = result.get("Joint") or []
        if joint:
            assert joint[0] == current and joint[1] in plausible
            guided = joint[1]
    eligible = admit(claim, before)
    return {
        "role": claim.role,
        "own": claim.own,
        "paths": len(live),
        "word": next(iter(plausible), None),
        "flat": flat,
        "guided": guided,
        "check": eligible,
        "guarded": eligible if eligible == guided else None,
        "flatChecked": eligible if eligible == flat else None,
    }
