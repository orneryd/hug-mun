"""Two feedback searches over an immutable conversation, no evaluation labels."""

import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import pairwise

import numpy as np
from clauses import tokens
from implicit_anchor import keywords
from reader import digest

TIME = re.compile(
    r"\b(?:before|after|earlier|later|then|since|previously|until|subsequently|yesterday|today|tomorrow|next|finally|initially)\b|\b\d{4}-\d\d-\d\d\b",
    re.IGNORECASE,
)
WHY = re.compile(
    r"\b(?:because|therefore|caus(?:e|ed|ing)|as a result|due to|led to|resulted in|consequently|succeeded|failed|prevented|enabled|resolved)\b",
    re.IGNORECASE,
)


def adjacency(edges):
    graph = defaultdict(set)
    for left, right in edges:
        graph[left].add(right)
        graph[right].add(left)
    return graph


def report_trail(row):
    seeds = set()
    links = []
    for entity in row["Hybrid"]:
        path = row["paths"][entity].get("report", [])
        seeds.update(path[:1])
        links.extend(pairwise(path))
    return seeds, links


@dataclass(frozen=True)
class Hit:
    row: int
    pos: str
    active: bool
    linked: bool


class Corpus:
    def __init__(self, turns, paths, index):
        self.turns = turns
        self.index = index
        self.row = {t: i for i, t in enumerate(turns)}
        self.terms = {}
        self.words = defaultdict(set)
        self.cues = [set(), set()]
        self.signal = np.zeros((2, len(turns)))
        for k, p in paths.items():
            quote = p["Quote"]
            i = self.row[p["Turn"]]
            self.terms[k] = tokens(quote)
            for w in self.terms[k]:
                self.words[w].add(i)
            for channel, pattern in enumerate((TIME, WHY)):
                if pattern.search(quote):
                    self.cues[channel].add(k)
                    self.signal[channel, i] = 1.0
        self.paths = paths
        self.where = {w: np.array(sorted(s), dtype=int) for w, s in self.words.items()}
        self.valid = np.array([t in index for t in turns])


def follow(graph, frontier):
    return {p for seed in frontier for p in graph.get(seed, ())}


def feedback(corpus, previous, shared, exclude):
    weight = Counter()
    active = [h for h in previous if h.active][:8]
    for h in active:
        for word in keywords(corpus.paths[h.pos]["Quote"]) - exclude:
            frequency = len(corpus.words.get(word, ()))
            if 2 <= frequency <= max(2, len(corpus.turns) // 3):
                weight[word] += 2 if h.row in shared else 1
    return set(sorted(weight, key=lambda w: (-weight[w], len(corpus.words[w]), w))[:4])


def search(corpus, channel, graph, seeds, base, original, hint, previous, shared):
    expansion = feedback(corpus, previous, shared, original | hint)
    neighbors = follow(graph, seeds | {x.pos for x in previous})
    link = np.zeros(len(base))
    for pos in neighbors:
        link[corpus.row[corpus.paths[pos]["Turn"]]] = 1.0
    scores = base + 0.04 * corpus.signal[channel] + 0.10 * link
    for words, scale in ((hint, 0.10), (expansion, 0.08)):
        for word in sorted(words):
            if word in corpus.where:
                scores[corpus.where[word]] += scale / len(words)
    scores[~corpus.valid] = -np.inf
    order = np.argsort(-scores, kind="stable")
    hits = []
    for j in order[:24]:
        i = int(j)
        if not corpus.valid[i]:
            continue

        def evidence(k):
            return (
                k in neighbors,
                k in corpus.cues[channel],
                len(corpus.terms[k] & (hint | expansion)),
            )

        ids = corpus.index[corpus.turns[i]]
        pos = max(ids, key=lambda k: (evidence(k), len(corpus.terms[k] & original)))
        hits.append(Hit(i, pos, any(evidence(pos)), pos in neighbors))
    return tuple(hits)


def overlap(state):
    return {h.row for h in state[0] if h.active} & {h.row for h in state[1] if h.active}


def iterate(step, initial, limit=4):
    state = initial
    seen = {state: 1}
    log = [state]
    for n in range(2, limit + 1):
        new = step(state)
        log.append(new)
        if new in seen:
            return log, "stable" if new == state else "cycle"
        seen[new] = n
        state = new
    return log, "limit"


def loops(pool, corpus, graphs, seeds, base, question, words, *, joint_limit=4):
    original = tokens(question)
    hints = [tokens(x) for x in words]

    def step(state, coupled):
        common = overlap(state) if coupled else set()
        pending = [
            pool.submit(
                search,
                corpus,
                c,
                graphs[c],
                seeds,
                base,
                original,
                hints[c],
                state[c],
                common,
            )
            for c in (0, 1)
        ]
        return tuple(x.result() for x in pending)

    initial = step(((), ()), False)
    independent, why = iterate(lambda state: step(state, False), initial)
    joint, stop = iterate(lambda state: step(state, True), initial, joint_limit)
    return independent, why, joint, stop


def single(frontier, order):
    first = [h.row for h in frontier]
    used = set(first)
    return first + [int(j) for j in order if j not in used]


def fusion(state, order, agree=None, verified=None):
    # An observation that appears on only one path remains available.
    rank = Counter()
    for side in state:
        for i, h in enumerate(side, 1):
            rank[h.row] += 1 / (60 + i)
    for i in agree or ():
        rank[i] += 1 / 61
    for i in verified or ():
        rank[i] += 1.0
    first = sorted(rank, key=lambda i: (-rank[i], i))
    return first + [int(j) for j in order if j not in rank]


def provisional(scope, left, right, rounds, owner=None):
    def path(hit):
        return {
            "scope": scope,
            "event": hit.pos if owner is None else owner.get(hit.pos, hit.pos),
            "subject": "",
            "claim": "",
            "source": hit.pos,
            "origin": "",
            "reported": int(hit.pos[1:].split(".")[0]),
            "replaced": None,
            "attested": False,
        }

    t, c = path(left), path(right)
    return {
        "temporal": t,
        "causal": c,
        "known": max(t["reported"], c["reported"]),
        "causeAt": None,
        "effectAt": None,
        "attributed": False,
        "independent": False,
        "surveyed": False,
        "conflicts": [],
        "rounds": rounds,
        "accesses": 0,
    }


def reconcile(scope, state, rounds, apply, owner=None):
    by_report = [{h.row: h for h in side} for side in state]
    ids = sorted(overlap(state))
    proposals = [
        provisional(scope, by_report[0][i], by_report[1][i], rounds, owner) for i in ids
    ]
    decisions = apply(proposals) if ids else []
    meets = set()
    verified = set()
    for i, proposal, (match, admit) in zip(ids, proposals, decisions, strict=True):
        assert match == (proposal["temporal"]["event"] == proposal["causal"]["event"])
        if match:
            meets.add(i)
        if admit:
            verified.add(i)
    assert not verified
    return meets, verified


def summarize(state):
    ids = [{h.row for h in side} for side in state]
    both = [{h.pos for h in side if h.linked} for side in state]
    return {
        "common": len(ids[0] & ids[1]),
        "activated": len(overlap(state)),
        "time_hops": len(both[0]),
        "cause_hops": len(both[1]),
        "joint_hops": len(both[0] & both[1]),
        "state": digest(
            [[(h.row, h.pos, h.active, h.linked) for h in side] for side in state]
        ),
    }
