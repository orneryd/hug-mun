"""Classify the requested operation without using metadata. Keep excerpts retrieval-only."""

import re
from collections import defaultdict

from independent_search import terms
from quantity_ingest import mentions
from quantity_rules import classify_source
from span_read import LIMIT, bag


def route(question):
    q = question.casefold()
    if re.search(
        r"\b(?:report|call|message|tip) (?:received|logged)|\b(?:reported|called) first\b",
        q,
    ):
        return "receipt"
    if re.search(r"\b(?:sighting|observed|seen|saw|occurred) first\b", q):
        return "observed"
    if re.search(
        r"\b(?:how (?:much|many) (?:\w+ )?(?:more|less|fewer|longer|shorter)|(?:increase|decrease|change) (?:in|from)|how much did .* (?:increase|decrease|improve)|percentage point)\b",
        q,
    ):
        return "difference"
    if re.search(
        r"\bhow (?:late|early|far behind)|\bhow (?:many|much) .*?\b(?:ahead of schedule|behind schedule|early|late|delayed by)\b",
        q,
    ):
        return "deviation"
    if re.search(
        r"\b(?:how (?:many (?:days?|weeks?|months?|hours?|minutes?|years?)|long|much time)|time (?:difference|gap)|elapsed time)\b",
        q,
    ):
        return (
            "gap"
            if re.search(
                r"\b(?:between|after|before|from|until|since|elapsed|passed)\b", q
            )
            else "duration"
        )
    if re.search(
        r"\b(?:chronolog\w*|sequence|timeline|in (?:the )?order|order (?:of|in which|that)|progression|step by step|(?:first|earliest).*(?:then|last|next)|which .*first|what came first|what happened first)\b",
        q,
    ):
        return "sequence"
    return "other"


def fragment(text, limit, want, weights=None):
    if len(text) <= limit:
        return 0, len(text)
    # Keep the highest-overlap contiguous window, ending at a whole word if possible.
    words = list(re.finditer(r"\S+", text))
    if not words:
        return 0, 0
    scores = [
        int(bool(want & bag(w[0])))
        if weights is None
        else sum(weights.get(term, 0) for term in bag(w[0]))
        for w in words
    ]
    best = (-1, 0, 0)
    pos = total = 0
    for i, w in enumerate(words):
        total += scores[i]
        while pos <= i and w.end() - words[pos].start() > limit:
            total -= scores[pos]
            pos += 1
        if pos <= i:
            a, b = words[pos].start(), w.end()
            best = max(best, (total, b - a, -a))
    _, size, offset = best
    return -offset, size - offset


def full_label(key, start, end):
    return f"[{key}@{start}:{end}] "


def spread(bank, keys, question, label=full_label, weights=None):
    """Allocate one useful source slice per report, then restore neighbouring statements."""
    want = bag(question)
    choices = {}
    for k in keys:
        ids = [i for i, x in enumerate(bank[k]) if any(c.isalnum() for c in x[2])]
        if ids:
            choices[k] = sorted(ids, key=lambda i, k=k: -len(bag(bank[k][i][2]) & want))
    remaining = LIMIT
    out = defaultdict(list)
    for depth in range(max(map(len, choices.values()), default=0)):
        if remaining < 20:
            break
        for rank, (k, ids) in enumerate(choices.items()):
            if depth >= len(ids):
                continue
            idx = ids[depth]
            lo, hi, text = bank[k][idx][:3]
            assert hi - lo == len(text)
            cap = remaining if depth else remaining // (len(choices) - rank)
            budget = cap - len(label(k, hi, hi)) - 1
            if budget < 1:
                continue
            if depth and len(text) > budget:
                continue
            a, b = fragment(text, budget, want, weights)
            if b <= a or not any(c.isalnum() for c in text[a:b]):
                continue
            cost = len(label(k, lo + a, lo + b)) + b - a + 1
            assert 0 < cost <= cap
            remaining -= cost
            out[k].append((idx, a, b))
    return LIMIT - remaining, {k: sorted(out[k]) for k in bank if k in out}


def measure(text):
    found = list(mentions("", 0, text))
    if len(found) != 1 or "?" in text:
        return None
    r = found[0][0]
    code = classify_source(text, r)[0]
    if code == "U":
        return None
    start = r["offset"]
    return code, r["days"], start, start + len(r["literal"])


def accept(kind, match, unique, risk):
    return kind and match and unique and not risk


def choose(op, query, records):
    wanted = set(terms(query))
    demand = {"duration": "D", "gap": "GB", "deviation": "LR"}.get(op, "")
    best = []
    for r in records:
        overlap = {
            w for w in wanted & set(terms(r["text"])) if len(w) > 2 and not w.isdigit()
        }
        overlap -= set(
            terms(
                "days weeks how many long take took after before between delayed last lasted hours time spent did finish"
            )
        )
        best.append((len(overlap), r))
    applicable = [(n, r) for n, r in best if r["kind"] in demand]
    top = max((n for n, _ in applicable), default=0)
    winners = [r for n, r in applicable if n == top]
    same = len({r["value"] for r in winners}) == 1
    flags = [bool(applicable), top >= 2, same, any(r["risk"] for r in winners)]
    return (winners[0] if accept(*flags) else None), flags


VALUE = re.compile(
    r"(?<![\d.,-])(\d+)\s*(%|hours?\b|minutes?\b|days?\b|weeks?\b|[a-z]+s\b)",
    re.IGNORECASE,
)


def difference(text):
    observations = [
        (int(m[1]), m[2].lower().removesuffix("s")) for m in VALUE.finditer(text)
    ]
    if len(observations) != 2 or observations[0][1] != observations[1][1]:
        return None
    return observations[0][0], observations[1][0], observations[0][1]
