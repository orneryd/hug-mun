"""Lossless report partition and separate source-addressed event constraints."""

import itertools
import re

SENTENCE = re.compile(r"(?:[.!?;](?=\s|$)|\n+|[•])")
JOIN = re.compile(r"[,](?=\s)|\b(?:and|but|then|before|after|while)\b", re.IGNORECASE)
REVIEW = re.compile(
    r"\b(?:if|unless|would|could|might|should|perhaps|maybe|not|never|allegedly|reportedly|denied|denies|pretend|imagine|assume|claimed|planned|supposed)\b|n['’]t\b|[?\"“”]",
    re.IGNORECASE,
)


def partition(text, frames):
    # Preserve even verbless fragments, addresses count Unicode codepoints.
    if not text:
        return []
    heads = [r[2] for r in frames]
    assert heads == sorted(set(heads))
    cuts = [0]

    def finish(end):
        start = cuts[-1]
        if end > start and text[start:end].strip():
            cuts.append(end)

    for end in [m.end() for m in SENTENCE.finditer(text)] + [len(text)]:
        inside = [x for x in heads if cuts[-1] <= x < end]
        for left, right in itertools.pairwise(inside):
            matches = list(JOIN.finditer(text, left, right))
            if matches:
                # The separator nearest to the new head starts the next unit.
                m = matches[-1]
                finish(m.end() if m[0] == "," else m.start())
        finish(end)
    if len(cuts) == 1:
        cuts.append(len(text))
    else:
        cuts[-1] = len(text)
    return [
        [a, b, [x for x in heads if a <= x < b]] for a, b in itertools.pairwise(cuts)
    ]


def relations(text, frames, pairs, dates):
    by_start = {f[2]: f for f in frames}
    edges = []
    for left, right, lo, hi, word, lt, rt in pairs:
        assert (
            text[lo:hi].lower() == word
            and left != right
            and left in by_start
            and right in by_start
        )
        flags = set(by_start[left][7] + by_start[right][7])
        if lt != "VBD" or rt != "VBD":
            flags.add("tense")
        if REVIEW.search(text):
            flags.add("review")
        blocked = sorted(flags - {"embedded"})
        edges.append([left, right, lo, hi, word, blocked])
    anchors = []
    for sentence, x, y, predicate, role, day in dates:
        if not predicate or text.count(sentence) != 1:
            continue
        base = text.index(sentence)
        start = base + predicate[0]
        if start not in by_start or by_start[start][3] != base + predicate[1]:
            continue
        flags = set(by_start[start][7]) - {"embedded"}
        if REVIEW.search(sentence):
            flags.add("review")
        anchors.append([start, base + x, base + y, role, day, sorted(flags)])
    return edges, anchors


def encode(text, frames, pairs, dates):
    parts = partition(text, frames)
    edges, anchors = relations(text, frames, pairs, dates)
    return {"parts": parts, "edges": edges, "dates": anchors}
