"""Candidate spans in report order. Never equate a report path with an event date."""

import re
from collections import Counter

from contribution import STOP
from facets import TOKEN

META = {
    "across",
    "throughout",
    "conversations",
    "order",
    "ordered",
    "chronology",
    "chronological",
    "sequence",
    "sequentially",
    "steps",
    "items",
    "only",
    "mention",
    "mentioned",
    "list",
    "different",
    "aspects",
    "previously",
    "brought",
    "evolution",
    "evolve",
    "evolved",
    "before",
    "after",
    "until",
    "since",
    "between",
    "during",
    "earlier",
    "later",
    "happened",
    "timeline",
    "from",
    "walk",
    "through",
} | STOP
MARKER = re.compile(
    r"\b(?:order|chronolog\w*|sequence|evolv\w*|timeline|progression|first|last|earlier|later|then)\b"
)
SPLIT = re.compile(
    r"\b(?:before|after|until|since|followed by|prior to|subsequent to)\b"
)


def terms(text):
    return {
        w
        for w in TOKEN.findall(text.casefold())
        if w not in META and (len(w) > 1 or w.isdigit())
    }


def decompose(text):
    text = " ".join(text.casefold().split())
    interval = re.search(r"\b(?:between (.+?) and |from (.+?) to )(.+)", text)
    if interval:
        a, b = interval[1] or interval[2], interval[3]
    elif m := SPLIT.search(text):
        a, b = text[: m.start()], text[m.end() :]
        if not terms(a) and "," in b:
            a, b = b.split(",", 1)
    elif MARKER.search(text):
        core = terms(text.split("?")[0])
        return ("topic", core, core) if core else ("unbound", set(), set())
    else:
        return "other", set(), set()
    left, right = terms(a), terms(b)
    if not left or not right or left == right:
        return "unbound", left, right
    return "explicit", left, right


def anchors(postings, clues, guided):
    counts = Counter(k for token in clues for k in postings[token])
    return {k for k, n in counts.items() if n >= min(2, len(clues)) or k in guided}


def between(ids, left, right):
    """Union of closed paths joining two distinct positions in a single chain."""
    a = [j for j, k in enumerate(ids) if k in left]
    b = [j for j, k in enumerate(ids) if k in right]
    if not a or not b:
        return ()
    start = min(a[0], b[0])
    end = max(a[-1], b[-1])
    return ids[start : end + 1] if start < end else ()


def connect(streams, left, right):
    linked = set()
    traversed = 0
    for ids in streams:
        path = between(ids, left, right)
        if path:
            linked.update(path)
            traversed += 1
    return linked, traversed
