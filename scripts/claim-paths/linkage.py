"""Candidate assertion matches. Even the strongest link has no write authority."""

import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import combinations
from math import log

from role_match_parse import ALIAS

SKIP = {
    "thing",
    "way",
    "lot",
    "bit",
    "kind",
    "time",
    "day",
    "week",
    "month",
    "year",
    "today",
    "tomorrow",
    "yesterday",
    "morning",
    "evening",
    "afternoon",
    "night",
    "anyone",
    "someone",
    "everything",
    "anything",
    "question",
    "help",
    "example",
}
WEAK = {
    "want",
    "need",
    "like",
    "think",
    "tell",
    "ask",
    "help",
    "try",
    "know",
    "look",
    "say",
    "share",
    "suggest",
    "get",
    "give",
    "make",
    "have",
    "do",
}


@dataclass(frozen=True)
class Field:
    lo: int
    hi: int
    actors: frozenset
    anchors: frozenset
    predicates: frozenset
    years: frozenset
    certain: bool


def fields(sentences):
    result = []
    for sent in sentences:
        parts = defaultdict(list)
        for i, t in enumerate(sent):
            # Assign each token to its nearest governing verb, including embedded clauses.
            head = i
            for _ in range(len(sent)):
                _, _, _, pos, dep, parent, _ = sent[head]
                if pos == "VERB" or dep == "ROOT" or parent == head:
                    break
                head = parent
            parts[head].append(t)
        for tokens in parts.values():
            nouns = set()
            actors = set()
            verbs = set()
            years = set()
            certain = True
            for start, size, w, pos, dep, _, ent in tokens:
                if dep == "neg" or w in (
                    "would",
                    "may",
                    "could",
                    "might",
                    "if",
                    "?",
                    "plan",
                    "hope",
                    "will",
                    "intend",
                ):
                    certain = False
                if ent == "DATE" and re.fullmatch(r"(?:19|20)\d\d", w):
                    years.add(w)
                if pos == "PROPN" and dep in {"nsubj", "poss"}:
                    actors.add(w)
                if (
                    ent in ("DATE", "TIME")
                    or len(w) < 2
                    or not any(c.isalpha() for c in w)
                ):
                    continue
                if pos in ("PROPN", "NOUN") and w not in SKIP:
                    nouns.add(ALIAS.get(w, w))
                elif pos == "VERB" and w not in WEAK:
                    verbs.add(ALIAS.get(w, w))
            if nouns or verbs:
                result.append(
                    Field(
                        tokens[0][0],
                        tokens[-1][0] + tokens[-1][1],
                        frozenset(actors),
                        frozenset(nouns),
                        frozenset(verbs),
                        frozenset(years),
                        certain,
                    )
                )
    return result


def affinity(x, y):
    # Disagreement blocks this assertion pairing only. Unknowns never establish agreement.
    nouns = x.anchors & y.anchors
    if not nouns or (x.actors and y.actors and x.actors.isdisjoint(y.actors)):
        return None
    if x.years and y.years and x.years.isdisjoint(y.years):
        return None
    shared = x.predicates & y.predicates
    same_actor = x.actors & y.actors
    same_year = x.years & y.years
    return (
        2 * len(nouns) / (len(x.anchors) + len(y.anchors))
        + 0.5 * bool(shared)
        + 0.25 * bool(same_actor)
        + 0.25 * bool(same_year)
        + 0.1 * (x.certain and y.certain)
    )


def features(parts):
    return frozenset(w for x in parts for w in x.anchors | x.predicates)


def compare(left, right):
    best = None
    for x in left:
        for y in right:
            score = affinity(x, y)
            if score is not None:
                cand = (score, x.lo, x.hi, y.lo, y.hi)
                if best is None or cand > best:
                    best = cand
    return best


def weight_terms(keys, words):
    counts = Counter(w for k in keys for w in words[k])
    return {k: 1 + log((1 + len(keys)) / (n + 1)) for k, n in counts.items()}


def candidates(keys, turns, vecs, qvec, parts, words, qwords, limit, cache, raw):
    # Both methods compete for at most the same number of edges on the same snapshot.
    order = sorted(keys, key=turns.get)
    weights = weight_terms(keys, words)

    def weight(xs):
        return sum(weights.get(w, 0) for w in sorted(xs))

    qhits = {k: words[k] & qwords for k in order}
    focus = {k: float(vecs[k] @ qvec) for k in order}
    normal = max(1, weight(qwords))
    structured = []
    plain = []
    for a, b in combinations(order, 2):
        if turns[a] == turns[b]:
            continue
        if (a, b) not in cache:
            same = raw[a] & raw[b]
            if not any(w.isalpha() for w in same):
                cache[a, b] = None
            else:
                sim = float(vecs[a] @ vecs[b]) + 2 * len(same) / (
                    len(raw[a]) + len(raw[b])
                )
                cache[a, b] = sim, compare(parts[b], parts[a])
        pair = cache[a, b]
        if pair is None:
            continue
        sim, match = pair
        # Evidence in both reports should help, including complementary terms.
        query = (
            weight(qhits[a] | qhits[b]) + min(weight(qhits[a]), weight(qhits[b]))
        ) / normal
        query += focus[a] + focus[b]
        plain.append((sim, b, a, query))
        if match is not None:
            structured.append((sim + match[0], b, a, query, match[1:]))

    def pick(rows):
        rows.sort(reverse=True)
        chosen = rows[:limit]
        return [[r[1], r[2]] for r in chosen], [
            [r[1], r[2]] for r in sorted(chosen, key=lambda r: -r[3])[:4]
        ]

    base, fbase = pick(plain)
    typed, ftyped = pick(structured)
    return typed, base, ftyped, fbase, [r[4] for r in structured[:limit]]


def reserve(order, turns, cache, original=None):
    # candidates() must first populate cache for all strict-time pairs.
    stable = defaultdict(list)
    for b, a in original or []:
        stable[b].append(a)
    typed = []
    plain = []
    evidence = []
    for b in order:
        targets = stable[b]
        if original is not None and not targets:
            continue
        if targets:
            typed.append([b, targets[0]])
            plain.append([b, targets[0]])
            evidence.append(None)
            if len(targets) == 1:
                continue
        options = []
        comparisons = []
        for a in order:
            if turns[a] >= turns[b] or a in targets[:1]:
                continue
            pair = cache[a, b]
            if pair is None:
                continue
            sim, m = pair
            options.append((sim, a))
            if m is not None:
                comparisons.append((sim + m[0], a, m[1:]))
        count = 1 if targets else 2
        selected = sorted(comparisons, reverse=True)[:count]
        for _, a, span in selected:
            typed.append([b, a])
            evidence.append(span)
        if targets and not selected:
            typed.append([b, targets[1]])
            evidence.append(None)
        for _, a in sorted(options, reverse=True)[:count]:
            plain.append([b, a])
        if targets and not options:
            plain.append([b, targets[1]])
    if original is not None:
        assert len(typed) == len(original) == len(plain)
    return typed, plain, evidence


def early(order, turns, cache, seed, flat, query_words, words, vectors, qvec, use_rank):
    # Score before the link limit, using only the frozen blind ranks.
    weights = weight_terms(order, words)

    def mass(ws):
        return sum(weights.get(w, 0) for w in sorted(ws))

    support = {k: words[k] & query_words for k in order}
    size = max(mass(query_words), 1)
    focus = {k: float(vectors[k] @ qvec) for k in order}
    ranks = Counter()
    for sequence in (seed, flat):
        for j, k in enumerate(sequence, 1):
            ranks[k] += 1 / (5 + j)
    all_rows = []
    for a, b in combinations(sorted(order, key=turns.get), 2):
        if turns[a] == turns[b] or cache[a, b] is None:
            continue
        sim, match = cache[a, b]
        common = (
            mass(support[a] | support[b]) + min(mass(support[a]), mass(support[b]))
        ) / size
        score = (
            (ranks[a] + ranks[b] + 0.05 * common)
            if use_rank
            else (focus[a] + focus[b] + common)
        )
        all_rows.append((score, sim, b, a, match))
    plain = [[b, a] for _, _, b, a, _ in sorted(all_rows, reverse=True)[:4]]
    eligible = sorted(
        ((s, sim + m[0], b, a, m[1:]) for s, sim, b, a, m in all_rows if m is not None),
        reverse=True,
    )[:4]
    return (
        [[b, a] for _, _, b, a, _ in eligible],
        plain,
        [span for *_, span in eligible],
    )
