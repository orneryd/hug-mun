"""Find a requested value within an already retrieved request and response."""

import re
import sys
from functools import lru_cache
from pathlib import Path

from guided_replies import sentences
from intact_replies import price, run
from timeline_axes import keywords

STUDY = "temporal-answer-spans"
ARMS = ("paired", "opening", "typed", "context", "wide_control", "wide_context")
# A type is a search hint, never evidence that the candidate value is true.
SLOTS = [
    (
        r"\b(?:when|date|time|day|year|how long|deadline|duration|schedule)\b",
        r"(?i)\b(?:\d{4}|\d{1,2}:\d\d|\d+\s+(?:days?|weeks?|hours?|months?|years?)|(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+\d+|(?:mon|tues|wednes|thurs|fri|satur|sun)day)\b",
    ),
    (
        r"\b(?:how much|how many|cost|price|amount|budget|number|total|rate|percentage)\b",
        r"[$£€]?\b\d+(?:[.,]\d+)*%?",
    ),
    (
        r"\b(?:who|whose|name|where|location|place|city|person)\b",
        r"\b[A-Z][a-z]{2,}(?:\s+[A-Z][a-z]{2,})+\b",
    ),
    (
        r"\b(?:how|do|did|steps?|suggest\w*|recommend\w*|advice|plan\w*|action\w*|help)\b",
        r"(?i)(?:^\s*(?:[-*]|\d+[.)])|\b(?:use|try|check|add|set|choose|make|keep|consider|should|need to|start|avoid|include|create)\b)",
    ),
]
PATTERNS = [(re.compile(q, re.IGNORECASE), re.compile(value)) for q, value in SLOTS]


@lru_cache(maxsize=4096)
def features(text):
    result = []
    for a, b, words in sentences(text):
        locations = {}
        for j, (_, p) in enumerate(PATTERNS):
            m = p.search(text, a, b)
            if m:
                locations[j] = (m.start() + m.end()) // 2
        result.append((a, b, words, locations))
    return result


def choose(text, parent, want, slots, old):
    candidates = features(text)
    prior = set()
    best = [None, None]
    centers = [sum(old) // 2] * 2
    parent_hit = parent & want
    support = 0
    for a, b, terms, locations in candidates:
        own = terms & want
        support = max(support, len(own))
        matches = [j for j in slots if j in locations]
        if matches:
            # One-hop context may supply a missing question term, provided the
            # preceding assertion is adjacent or this reply has a matching parent.
            shared = prior | parent_hit
            for mode, context in enumerate((set(), shared)):
                anchor = own | context
                if not anchor:
                    continue
                key = (len(anchor), len(own), len(matches), len(terms - want), -a)
                if best[mode] is None or key > best[mode]:
                    best[mode] = key
                    centers[mode] = locations[matches[0]]
        prior = own
    return centers, 1 + min(4, support) + min(3, len(parent_hit))


def allocate(caps, weights, total):
    if (
        len(caps) != len(weights)
        or any(k < 25 or k > 420 for k in caps)
        or any(w < 1 for w in weights)
    ):
        raise ValueError("invalid budget inputs")
    size = [25] * len(caps)
    left = total - sum(size)
    if left < 0 or total > sum(caps):
        raise ValueError("infeasible allowance")
    while left:
        available = [i for i, c in enumerate(caps) if c > size[i]]
        weight = sum(weights[i] for i in available)
        start = left
        for i in available:
            add = min(left, caps[i] - size[i], max(1, start * weights[i] // weight))
            size[i] += add
            left -= add
    return size


def window(text, center, width):
    if not 25 <= width <= min(420, len(text)):
        raise ValueError("invalid window")
    start = max(0, min(len(text) - width, center - width // 2))
    return start, start + width


def select(docs, links, rows, extra, q):
    want = keywords(q)
    slots = [i for i, (p, _) in enumerate(PATTERNS) if p.search(q)]
    selected = {x[0] for x in rows}
    signals = []
    for k, a, lo, hi in extra:
        if k not in selected or links.get(k) != a:
            raise ValueError("ungrounded reply")
        _, _, parent, text = docs[k]
        signals.append(choose(text, keywords(parent), want, slots, (lo, hi)))
    sizes = allocate(
        [min(420, len(docs[k][3])) for k, *_ in extra],
        [w for _, w in signals],
        sum(hi - lo for _, _, lo, hi in extra),
    )
    result = {m: [] for m in ARMS}
    for row, (centers, _), width in zip(extra, signals, sizes, strict=True):
        k, a, lo, hi = row
        text = docs[k][3]
        use = [
            (lo, hi),
            (0, hi - lo),
            window(text, centers[0], hi - lo),
            window(text, centers[1], hi - lo),
            window(text, (lo + hi) // 2, width),
            window(text, centers[1], width),
        ]
        for m, (left, right) in zip(ARMS, use, strict=True):
            result[m].append([k, a, left, right])
    assert result["paired"] == extra
    assert len({sum(map(price, packet)) for packet in result.values()}) == 1
    return result


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]), selector=select)
