"""Find new reports using only the question, visible source text and a blind index."""

import math
from collections import defaultdict
from heapq import nlargest
from itertools import zip_longest

from action_bank import actions, mentions
from activity import annotate
from measured_spans import topics
from source_inventory import vocab
from timeline_axes import keywords


def mass(words, idf):
    return sum(idf.get(w, 0) for w in sorted(words))


class Index:
    def __init__(self, bank, cues):
        self.bank = bank
        self.cues = cues
        self.keys = list(bank)
        self.idx = {k: i for i, k in enumerate(bank)}
        self.terms, self.idf = vocab(bank)
        self.pos = defaultdict(list)
        self.rows = {}
        for k, spans in bank.items():
            for j, span in enumerate(spans):
                if len(span[2]) > 480:
                    continue
                addr = (k, j)
                ws = keywords(span[2])
                self.rows[addr] = ws
                for w in sorted(ws):
                    self.pos[w].append(addr)

    def queries(self, q, rows, similarity):
        topic = topics(q)
        anchors = []
        for k, j, a, b in rows:
            addr = (k, j)
            if addr in self.rows and a == 0 and b == len(self.bank[k][j][2]):
                weight = mass(topic & self.rows[addr], self.idf) + 6 * similarity[k]
                anchors.append((-weight, self.idx[k], j, addr))
        anchors = [r[-1] for r in sorted(anchors)[:24]]
        proposals = []
        seen = set()

        def add(items, anchor):
            for _, _, predicate, _, near in items:
                if predicate in seen or len(proposals) >= 8:
                    continue
                seen.add(predicate)
                words = set(near) - topic
                focus = sorted(words, key=lambda w: (-self.idf.get(w, 0), w))[:4]
                proposals.append((predicate, set(focus) | {predicate}, anchor))

        add(mentions(q), None)
        for k, j in anchors:
            add(self.cues[k][j], (k, j))
        return topic, anchors, proposals

    def select(self, q, rows, sim):
        shown = {r[0] for r in rows}
        topic, anchors, actions = self.queries(q, rows, sim)
        if not anchors or len(shown) == len(self.keys):
            return [], [], 0
        unseen = [k for k in self.keys if k not in shown]
        score = defaultdict(float)
        for w in sorted(topic):
            for addr in self.pos[w]:
                if addr[0] not in shown:
                    score[addr] += self.idf[w]
        best = {}
        for addr, value in score.items():
            k = addr[0]
            norm = value / math.sqrt(8 + len(self.rows[addr]))
            if k not in best or norm > best[k][0]:
                best[k] = (norm, addr)
        dense = nlargest(96, unseen, key=sim.__getitem__)
        # The first channel sees the original question only.
        base = set(dense) | set(best)

        def preferred(k):
            if k in best:
                return best[k][1]
            return next(
                ((k, j) for j in range(len(self.bank[k])) if (k, j) in self.rows), None
            )

        def strength(addr):
            return (
                score.get(addr, 0) / math.sqrt(8 + len(self.rows[addr]))
                + 4 * sim[addr[0]]
            )

        raw = [
            a for k in sorted(base, key=self.idx.get) if (a := preferred(k)) is not None
        ]
        first = nlargest(24, raw, key=strength)

        def anchor(addr):
            k = addr[0]

            def affinity(a):
                shared = self.rows[addr] & self.rows[a]
                distance = abs(self.idx[k] - self.idx[a[0]])
                return mass(shared, self.idf) + 4 / (1 + distance)

            return max(anchors, key=affinity)

        ordinary = [(anchor(a), a) for a in first]
        channels = [ordinary]
        for predicate, focus, seed in actions:
            extra = defaultdict(float)
            for w in sorted(focus):
                for addr in self.pos[w]:
                    if addr[0] not in shown:
                        extra[addr] += self.idf[w]

            def local(addr, extra=extra, predicate=predicate, seed=seed):
                score = strength(addr) + extra[addr] / math.sqrt(
                    8 + len(self.rows[addr])
                )
                if predicate in self.rows[addr]:
                    score += 0.6
                if seed:
                    score += 1 / (1 + abs(self.idx[seed[0]] - self.idx[addr[0]]))
                return score

            ranked = nlargest(24, extra, key=local)
            if ranked:
                channels.append([(seed, a) for a in ranked])
        multiple = []
        reached = set()
        for group in zip_longest(*channels):
            for pair in group:
                if pair is None or pair[1][0] in reached:
                    continue
                a, b = pair
                multiple.append((a or anchor(b), b))
                reached.add(b[0])
                if len(multiple) == 24:
                    break
            if len(multiple) == 24:
                break
        return ordinary, multiple, len(channels) - 1


def retrieve(execute, index, obs, pairs, q, qvec, vector):
    if not pairs:
        return {"joint": [], "flat": [], "both": 0, "one": 0}
    coords = sorted(
        {a for p in pairs for a in p}, key=lambda a: (index.idx[a[0]], a[1])
    )
    ids = {p: f"a{i}" for i, p in enumerate(coords, 1)}
    edges = [
        [ids[x], ids[y]] if index.idx[x[0]] > index.idx[y[0]] else [ids[y], ids[x]]
        for x, y in pairs
    ]
    assert len(set(map(tuple, edges))) == len(pairs) <= 24 and all(
        a[0] != b[0] for a, b in pairs
    )
    bank = index.bank
    req = {
        "Inspect": True,
        "Query": q,
        "Vector": qvec,
        "Cut": len(coords),
        "Reports": [
            {"ID": ids[k, j], "Text": bank[k][j][2], "Vector": vector(k), "Turn": i}
            for i, (k, j) in enumerate(coords, 1)
        ],
        "Actions": {
            ids[k, j]: r for k, j in coords if (r := actions(bank, index.cues, k, j))
        },
        "Evidence": {
            ids[k, j]: r for k, j in coords if (r := annotate(bank, obs, k, j))
        },
        "Links": edges,
    }
    result = execute(req)
    assert result.get("Live", []) == edges and result["Checked"] == int(
        bool(result["Joint"])
    )

    def ranked(hits):
        rank = {k: i for i, k in enumerate(hits)}

        def key(i):
            a, b = edges[i]
            return (
                int(a not in rank) + int(b not in rank),
                rank.get(a, 100) + rank.get(b, 100),
                i,
            )

        return sorted(range(len(edges)), key=key) if hits else []

    joint = ranked(result["Joint"])
    if joint:
        assert edges[joint[0]] == result["Joint"][:2]
    flat = result["Flat"]
    counts = [sum(a in flat for a in e) for e in edges]
    return {
        "joint": joint,
        "flat": ranked(flat),
        "both": counts.count(2),
        "one": counts.count(1),
    }
