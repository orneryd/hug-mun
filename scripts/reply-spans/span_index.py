"""Sentence candidates on immutable messages, in history-local code-point offsets."""

import math
import re
from collections import defaultdict

from cursor import wire
from read_slot import words
from select_reply import share, weights

BREAK = re.compile(r"""[.!?]+["')\]]*(?=\s|$)|\n+""")
ARMS = ("protected", "local", "continue", "preview", "neighbors")


def boundaries(text):
    start = 0
    for m in BREAK.finditer(text):
        if text[start : m.end()].strip():
            yield start, m.end()
        start = m.end()
    if text[start:].strip():
        yield start, len(text)


def excerpt(record, parent, l, r):
    assert 0 <= l < r <= len(record[-1])
    return wire([*record[:-1], parent, l, r, record[-1][l:r]])


class Index:
    def __init__(self, records, parents):
        self.records = records
        self.parents = parents
        self.ranges = {}
        self.postings = defaultdict(list)
        self.price = {}
        for k, row in records.items():
            self.price[k] = len(wire(row))
            if k not in parents:
                for term in words(row[-1]):
                    self.postings[term].append((k, -1))
                continue
            assert parents[k] in records
            text = row[-1]
            spans = list(boundaries(text))
            self.ranges[k] = spans
            for i, (l, r) in enumerate(spans):
                for term in words(text[l:r]):
                    self.postings[term].append((k, i))

    def lookup(self, query):
        by_key = defaultdict(set)
        by_span = defaultdict(lambda: defaultdict(set))
        for term in sorted(query):
            for k, i in self.postings.get(term, ()):
                by_key[k].add(term)
                if i >= 0:
                    by_span[k][i].add(term)
        return by_key, by_span

    def select(
        self, query, matched, pool, candidates, prior, prefix, cap, *, graph=False
    ):
        by_key, by_span = matched
        idf = weights(query, {k: by_key.get(k, ()) for k in pool})
        total = math.fsum(idf.values())
        scored = []
        excerpts = {}
        for rank, k in enumerate(candidates):
            full = share(by_key.get(k, ()), idf, total)
            best = 0
            if full:
                cuts = self.ranges[k]
                best, _, i = max(
                    (share(hit, idf, total), -(cuts[j][1] - cuts[j][0]), -j)
                    for j, hit in by_span[k].items()
                )
                excerpts[k] = -i
            base = prior[k] if graph else prior[k] / (1 + 9 * full)
            scored.append((base / (1 + 9 * best), base, rank, k))
        ordinary = [t[3] for t in sorted(scored, key=lambda t: (t[1], t[2]))]
        aligned = [t[3] for t in sorted(scored)]
        prefix_bytes = sum(self.price[k] for k in prefix)
        remaining = cap - prefix_bytes
        assert remaining >= 0
        targets = {}
        for mode in ARMS:
            pending = remaining // 4
            seen = []
            spent = 0
            if mode in ("continue", "preview", "neighbors"):
                for k in aligned:
                    if k not in excerpts:
                        continue
                    i = excerpts[k]
                    cuts = self.ranges[k]
                    extra = int(mode == "neighbors")
                    l = cuts[max(0, i - extra)][0]
                    r = cuts[min(len(cuts) - 1, i + extra)][1]
                    if r - l > pending:
                        continue
                    cost = len(excerpt(self.records[k], self.parents[k], l, r))
                    if cost <= pending and cost < self.price[k]:
                        seen.append([k, l, r])
                        spent += cost
                        pending -= cost
                    if pending < 8:
                        break
            queue = ordinary if mode in ("protected", "continue") else aligned
            left = remaining - spent
            opened = list(prefix)
            for k in queue:
                if self.price[k] <= left:
                    opened.append(k)
                    left -= self.price[k]
                if left < 8:
                    break
            targets[mode] = {
                "opened": opened,
                "spans": seen,
                "preview": spent,
                "bytes": cap - left,
            }
        return targets
