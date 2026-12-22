"""Provisional lookups over source-local passages and one checked graph hop."""

import re
from collections import defaultdict
from itertools import pairwise

from contribution import STOP

AXES = ("object", "person", "place", "date")
ARMS = ("intersect", "local", "exchange_only", "union", "words", "no_vote")
TOKEN = re.compile(r"\w+(?::\d+)?")
BREAK = re.compile(r"[.!?;\n]+")
BITS = {a: 1 << i for i, a in enumerate(AXES)}


def features(text, parsed):
    words = set(TOKEN.findall(text.casefold())) - STOP
    typed = {
        w: a
        for w, a in parsed.items()
        if TOKEN.fullmatch(w) and (w not in STOP or a == "date")
    }
    return typed, words


def graph(allowed, pairs, streams):
    links = defaultdict(set)

    def add(a, b, kind):
        if a == b or a not in allowed or b not in allowed:
            raise ValueError("invalid edge in snapshot")
        links[a].add((kind, b))
        links[b].add((kind, a))

    for a, b in pairs:
        add(a, b, "pair")
    for r in streams:
        ids = r["ids"]
        if not set(ids) <= allowed or len(ids) != len(set(ids)):
            raise ValueError("invalid chain")
        for a, b in pairwise(ids):
            add(a, b, "timeline")
    return {k: sorted(v) for k, v in links.items()}


class Postings:
    def __init__(self, docs, queries):
        self.scope = set(docs)
        vocab = set()
        for typed, words in queries:
            vocab.update(typed)
            vocab.update(words)
        self.rows = {w: defaultdict(list) for w in vocab}
        for k, text in docs.items():
            for j, part in enumerate(BREAK.split(text.casefold())):
                for w in set(TOKEN.findall(part)) & vocab:
                    self.rows[w][k].append(j)
        self.weight = {w: 1000000 // (1 + len(post)) for w, post in self.rows.items()}

    def query(self, query, visible, pending, links, base, bonus):
        assert not visible & pending and visible | pending <= self.scope
        typed, words = query
        local = defaultdict(dict)
        # Independent OR within each channel. The mask counts each axis once.
        counts = {}
        for a in AXES:
            seen = set()
            for w, axis in typed.items():
                if a != axis:
                    continue
                for k, spans in self.rows[w].items():
                    if k not in pending and k not in visible:
                        continue
                    if k in pending:
                        seen.add(k)
                    for j in spans:
                        mask, weight = local[k].get(j, (0, 0))
                        local[k][j] = (mask | BITS[a], max(weight, self.weight[w]))
            counts[a] = len(seen)
        lexical = defaultdict(int)
        for w in words:
            for k in self.rows[w]:
                if k in pending:
                    lexical[k] += 1
        # Keep the best local witness for each distinct set of clues.
        best = {}
        for k, spans in local.items():
            bucket = {}
            for j, (mask, weight) in spans.items():
                bucket[mask] = max(bucket.get(mask, (0, 0)), (weight, -j))
            best[k] = [(m, w, -j) for m, (w, j) in sorted(bucket.items())]
        direct, exchange, joined = {}, {}, {}
        for k in best.keys() & pending:
            neighbors = [
                (kind, other)
                for kind, other in links.get(k, ())
                if other in visible and other in best
            ]
            for mask, weight, j in best[k]:
                n = mask.bit_count()
                entry = (n, n, weight, 0, "local", k, j, j, mask, 0)
                for table in (direct, exchange, joined):
                    if entry > table.get(k, ()):
                        table[k] = entry
                for kind, other in neighbors:
                    for alt, w, h in best[other]:
                        if not alt & ~mask:
                            continue
                        entry = (
                            (mask | alt).bit_count(),
                            n,
                            weight,
                            w,
                            kind,
                            other,
                            j,
                            h,
                            mask,
                            alt,
                        )
                        joined[k] = max(joined[k], entry)
                        if kind == "pair" and entry > exchange[k]:
                            exchange[k] = entry

        def rank(table, minimum=2, guide=True):
            return sorted(
                (k for k, v in table.items() if v[0] >= minimum),
                key=lambda k: (
                    tuple(-n for n in table[k][:4]),
                    -base[k] - (bonus.get(k, 0) if guide else 0),
                    k,
                ),
            )

        queues = {
            "intersect": rank(joined),
            "local": rank(direct),
            "exchange_only": rank(exchange),
            "union": rank(joined, 1),
            "words": sorted(
                lexical, key=lambda k: (-lexical[k], -base[k] - bonus.get(k, 0), k)
            ),
            "no_vote": rank(joined, guide=False),
        }
        assert (
            set(queues["local"])
            <= set(queues["exchange_only"])
            <= set(queues["intersect"])
            <= set(queues["union"])
            <= pending
        )
        assert set(queues["words"]) <= pending
        return queues, joined, counts
