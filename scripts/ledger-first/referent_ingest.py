"""Local candidate bindings. Interpret each key inside one event's history only."""

import re
from collections import defaultdict

from fields_ingest import HEAD
from reader import digest

PERSON = re.compile(
    r"\b(?:[Mm]y|[Oo]ur) ([a-z]+)(?:,\s*| is | named | )([A-Z][a-z]+)\b"
)
THING = re.compile(
    r"\b(?:my|our|another|a|the) (?:(\w+) )?(bicycle|bike|truck|van|car|laptop|phone|scooter|camera|boat|watch|printer|computer|tablet|motorcycle)\b",
    re.IGNORECASE,
)
EDIT = re.compile(r"Correction:\s*I meant (.+?), not (.+?)[.!]?", re.IGNORECASE)
BAD = re.compile(
    r"\b(?:if|maybe|could|would|suppose|hypothetical|never|not|might|correction|instead|actually|possibly|wouldn't)\b|[?\"“”]",
    re.IGNORECASE,
)
AMBIG = re.compile(
    r"\b(?:my|our|another|his|her|their|him|them|someone|somebody|she|he|they)\b",
    re.IGNORECASE,
)
NAME = re.compile(r"\b[A-Z][a-z]+\b")
OPEN = {
    "The",
    "We",
    "It",
    "On",
    "And",
    "For",
    "At",
    "But",
    "Then",
    "This",
    "That",
    "Today",
    "Yesterday",
    "My",
    "Our",
    "After",
    "Before",
    "While",
    "When",
    "As",
    "In",
    "During",
    "Last",
    "Now",
    "A",
    "Just",
    "From",
    "Please",
    "Can",
    "What",
    "How",
    "Any",
    "Recently",
    "Meanwhile",
}
PREFIX = re.compile(r"[^.?!;\n]+[.?!;]?")
PRONOUN = re.compile(r"^\s*(her|him|them|it)\b", re.IGNORECASE)


def kind(x):
    m = HEAD.match(x["quote"])
    obj = m and PRONOUN.match(m["tail"])
    if not obj:
        return None
    return "thing" if obj[1].lower() == "it" else "person"


def entity(m, category):
    if category == "person":
        return m[1] + ":" + m[2].lower()
    noun = m[2].lower()
    return ("bicycle" if noun == "bike" else noun) + ":" + (m[1] or "").lower()


def target(text):
    for category, pattern in (("person", PERSON), ("thing", THING)):
        m = pattern.fullmatch(text)
        if m and text.lower().startswith(("my ", "our ")):
            return category, entity(m, category)
    return None


def chunks(text):
    return [m[0].strip() for m in PREFIX.finditer(text) if m[0].strip()]


def candidates(category, segments):
    found = []
    blocked = False
    for turn, s in segments:
        if BAD.search(s):
            blocked = True
            continue
        remainder = s
        for group, pattern in (("person", PERSON), ("thing", THING)):
            for m in list(pattern.finditer(remainder)):
                if group == category:
                    if not m[0].lower().startswith(("my ", "our ")):
                        blocked = True
                    else:
                        found.append((entity(m, category), turn, m[0]))
                remainder = (
                    remainder[: m.start()]
                    + " " * (m.end() - m.start())
                    + remainder[m.end() :]
                )
        if category == "person":
            blocked |= bool(
                AMBIG.search(remainder)
                or any(n not in OPEN for n in NAME.findall(remainder))
            )
        else:
            blocked |= bool(
                re.search(
                    r"\b(?:my|our|another|other|second)\b", remainder, re.IGNORECASE
                )
            )
    return found, blocked


def context(category, prefix, prior):
    # The current report takes precedence. Do not rescue a local ambiguity.
    here = chunks(prefix)[-2:]
    found, blocked = candidates(category, [(0, s) for s in here])
    if not found and not blocked and prior and len(here) < 2:
        t, text = prior
        clips = chunks(text)[-(2 - len(here)) :]
        found, blocked = candidates(category, [(t, s) for s in clips])
    return found, blocked


def choose(c):
    xs = c["targets"]
    return xs[0] if len(xs) == 1 and not c["blocked"] and xs[0] else None


def versions(case):
    first = choose(case["choice"])
    history = [(case["tick"], first)] if first else []
    for edit in case["edits"]:
        if (
            history
            and edit["sameScope"]
            and edit["typed"]
            and edit["nTargets"] == 1
            and edit["tick"] > history[-1][0]
            and edit["old"] == history[-1][1]
            and edit["fresh"]
            and edit["old"] != edit["fresh"]
        ):
            history.append((edit["tick"], edit["fresh"]))
    return history


def asof(case, cut):
    return next((v for tick, v in reversed(versions(case)) if tick <= cut), None)


def answers(case):
    return [asof(case, n) for n in case["reads"]]


def abstract(prefix):
    tail = chunks(prefix)[-2:]
    if not tail or any(BAD.search(line) for line in tail):
        return None
    joined = " ".join(tail)
    if (
        len(re.findall(r"\b(?:my|our|their|his|her|another)\b", joined, re.IGNORECASE))
        != 1
    ):
        return None
    m = re.search(r"\b(?:[Mm]y|[Oo]ur) ([a-z]+(?: [a-z]+){0,2}),\s*$", tail[-1])
    if not m or re.search(r"\b(?:and|or|but|versus|with|to|for|at|is|was)\b", m[0]):
        return None
    return m[1] + ":", 0, m[0]


def ingest(scope, raw, index, *, include_abstract=False):
    ledger = {}
    witnesses = {}
    by_turn = defaultdict(list)
    previous = None
    events = []
    heads = {}
    for turn, text in sorted(raw.items()):
        text = re.sub(r"\s*->->\s*[\d,]+\s*$", "", text)
        if re.match(r"^correction\b", text.strip(), re.IGNORECASE):
            parts = re.split(
                r"\s+because\s+", text.strip(), maxsplit=1, flags=re.IGNORECASE
            )
            edit = EDIT.fullmatch(parts[0])
            old, new = (target(edit[2]), target(edit[1])) if edit else (None, None)
            affected = (
                [
                    k
                    for k in by_turn[previous[0]]
                    if ledger[k]["category"] == old[0]
                    and asof(ledger[k]["case"], turn - 1) in (None, old[1])
                ]
                if previous and old
                else []
            )
            event = {
                "id": digest([scope, turn, text]),
                "scope": scope,
                "turn": turn,
                "source": text,
                "old": old[1] if old else None,
                "new": new[1] if new else None,
                "reason": parts[1].rstrip(".") if len(parts) > 1 else None,
                "candidates": affected,
                "CORRECTS": None,
                "SUPERSEDES": None,
            }
            events.append(event)
            if old and new:
                for k in affected:
                    entry = ledger[k]
                    case = entry["case"]
                    before = len(versions(case))
                    case["edits"].append(
                        {
                            "tick": turn,
                            "old": old[1],
                            "fresh": new[1],
                            "nTargets": len(affected),
                            "sameScope": entry["scope"] == scope,
                            "typed": old[0] == new[0],
                        }
                    )
                    case["reads"].extend([turn - 1, turn])
                    if len(versions(case)) > before:
                        event["CORRECTS"] = k
                        event["SUPERSEDES"] = heads[k]
                        heads[k] = event["id"]
                        witnesses[k].append([turn, text.strip()])
                        by_turn[turn].append(k)
        for x in index.get(turn, []):
            assert x["scope"] == scope and text[x["lo"] : x["hi"]] == x["quote"]
            category = kind(x)
            if not category:
                continue
            options, blocked = context(category, text[: x["lo"]], previous)
            if include_abstract and category == "thing" and not options:
                added = abstract(text[: x["lo"]])
                if added:
                    options, blocked = [added], False
            c = {"targets": [v for v, _, _ in options], "blocked": blocked}
            case = {"choice": c, "tick": turn, "edits": [], "reads": [turn - 1, turn]}
            key = x["key"]
            assert key not in ledger
            ledger[key] = {"scope": scope, "category": category, "case": case}
            heads[key] = key
            witnesses[key] = [[t or turn, q] for _, t, q in options]
            by_turn[turn].append(key)
        previous = (turn, text)
    for key, entry in ledger.items():
        entry["witnesses"] = witnesses[key]
        entry["digest"] = digest([key, entry])
    return ledger, events


def history(ledger, events, key, known):
    """Read a historical value and its accepted edits as of a report turn."""
    row = ledger[key]
    case = row["case"]
    changes = []
    head = key
    current = choose(case["choice"]) if known >= case["tick"] else None
    for e in events:
        if e["turn"] > known or e["CORRECTS"] != key:
            continue
        if e["scope"] != row["scope"] or e["SUPERSEDES"] != head or current != e["old"]:
            raise ValueError("broken correction history")
        changes.append(
            {
                k: e[k]
                for k in (
                    "id",
                    "turn",
                    "old",
                    "new",
                    "reason",
                    "CORRECTS",
                    "SUPERSEDES",
                )
            }
        )
        head = e["id"]
        current = e["new"]
    if current != asof(case, known) or len(changes) != sum(
        t <= known for t, _ in versions(case)[1:]
    ):
        raise ValueError("missing correction")
    return {"value": current, "changes": changes}
