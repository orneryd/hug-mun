"""Source-specific descriptors rank candidate links without merging their events."""

import math
import re
from collections import Counter
from itertools import product
from typing import NamedTuple

from date_links import choose, scores
from event_year import inspect
from field_retain import mentions
from independent_search import terms
from witness_gate import role

TYPED = re.compile(
    r"\b(?i:(project|trip|order|transaction|booking|ticket|flight|case|invoice|contract|vehicle|plate))\s+"
    r"(?:(?i:id|number|no\.)\s+)?#?([A-Z][a-z]{2,}|[A-Z0-9]+(?:-[A-Z0-9]+)*)\b"
)
CAUTION = re.compile(
    r"\b(?:instead|correction|wrong|not|cancelled|canceled|superseded|either|possibly|maybe)\b",
    re.IGNORECASE,
)
COMMON = set(
    terms(
        "project trip order transaction booking ticket flight case invoice contract vehicle plate started finished completed ended began first last time days weeks months year scheduled planned actually arrived went left today yesterday tomorrow about after before morning evening reported saw car near"
    )
)


class Side(NamedTuple):
    handle: tuple
    score: float
    text: str
    words: set
    eligible: bool


def mask(text):
    for lo, hi, *_ in reversed(list(mentions(text))):
        text = text[:lo] + " " + text[hi:]
    return text


def keys(text):
    return {(a.lower(), b.casefold()) for a, b in TYPED.findall(text)}


def evidence(texts, targets):
    """One typed key per side. Unknown, multi-valued and revised bindings remain provisional."""
    x, y = map(keys, texts)
    a, b = map(keys, targets)
    if any(CAUTION.search(t) for t in texts) or any(len(v) > 1 for v in (x, y, a, b)):
        return "uncertain"

    def different(l, r):
        return bool(l and r and l != r and next(iter(l))[0] == next(iter(r))[0])

    if different(x, a) or different(y, b):
        return "conflict"
    if different(x, y):
        return "distinct" if x == a and y == b else "conflict"
    return "shared" if x and x == y else "unknown"


def allow(same, conflict, uncertain, shared, soft, strict):
    return not (same or conflict) and (
        not strict or (not uncertain and (shared or soft))
    )


def admit(eligible, full, anchored, unique, strict):
    return eligible and full and unique and (not strict or anchored)


def options(scope, bank, targets, lists, fields, votes):
    query = [set(terms(mask(t))) for t in targets]
    bags = [set(terms(mask(x["text"]))) for x in bank]
    freq = Counter(w for bag in bags for w in bag)

    def weight(w):
        return math.log((len(bank) + 1) / (freq[w] + 0.5))

    def mass(ws):
        return sum(weight(w) for w in sorted(ws) if freq[w])

    rare = {
        w
        for w in set.union(*query) - COMMON
        if len(w) >= 3 and not w.isdigit() and 0 < freq[w] <= max(2, len(bank) / 4)
    }
    sides = []
    for side, indices in enumerate(lists):
        target = targets[side]
        want = query[side]
        specific = want - query[1 - side]
        denom = mass(want) + mass(specific) or 1
        opts = []
        for idx in indices:
            x = bank[idx]
            text = x["text"]
            j = 1
            if len(x["dates"]) > 1:
                group = fields[scope, x["turn"], x["start"], x["end"]]
                j = choose(scores(text, group, target))
                if not j:
                    continue
                link = group[j - 1]
                ok = bool(target and link.kind == role(target) and not link.risk)
                local = text[link.lo : link.a] + " " + text[link.b : link.hi]
            else:
                ok = inspect(bank, idx, target)[0] in (
                    "accepted",
                    "anchored",
                    "partial",
                )
                local = mask(text)
            words = set(terms(local))
            handle = (idx + 1, j)
            covered = (mass(words & want) + mass(words & specific)) / denom
            score = covered + 0.16 * votes[side][handle] + 0.05 * int(ok)
            opts.append(Side(handle, score, local, words, ok))
        sides.append(opts)
    for x, y in product(*sides):
        if x.handle == y.handle:
            continue
        state = evidence((x.text, y.text), targets)
        shared = x.words & y.words & rare
        support = state in ("shared", "distinct")
        soft = bool(shared)
        signals = [False, state == "conflict", state == "uncertain", support, soft]
        base = x.score + y.score + min(x.score, y.score)
        bonus = (
            0 if state == "uncertain" else 0.45 * support + 0.18 * min(2, len(shared))
        )
        yield (
            (x.handle, y.handle),
            {
                "state": state,
                "soft": int(soft),
                "eligible": int(x.eligible) + int(y.eligible),
                "independent": round(base * 100000),
                "linkscore": round((base + bonus) * 100000),
                "allowed": int(allow(*signals, False)),
                "anchor": int(allow(*signals, True)),
            },
        )


def rank(pairs, old):
    def ranked(feature, flag):
        return sorted(
            [p for p in pairs if not flag or pairs[p][flag]],
            key=lambda p: -pairs[p][feature],
        )

    wide = ranked("independent", None)
    linked = ranked("linkscore", "allowed")
    strict = ranked("linkscore", "anchor")
    return {
        "prior": old[:2],
        "wide": wide[:2],
        "instance": linked[:2],
        "strict": strict[:2],
        "retain": list(dict.fromkeys(old[:1] + linked))[:2],
    }
