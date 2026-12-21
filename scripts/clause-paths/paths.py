"""Follow source-linked predicates or windows, without declaring occurrences."""

from collections import Counter, defaultdict

import numpy as np
from parent_rank import rr
from search_chain import permute
from select_rows import bounds, candidates

ARMS = ("walk", "discussion", "windows", "actions", "spread")


def build(keys, texts, spans, queries):
    wanted = set().union(*queries)
    slots = defaultdict(list)
    df = Counter()
    for i, key in enumerate(keys):
        windows, clauses = candidates(texts[key], spans[key], wanted)
        seen = set()
        for j, content in windows:
            for t in content:
                slots[t].append((i, j, 0))
                seen.add(t)
        for j, (content, roles) in enumerate(clauses):
            for t in content | roles:
                slots[t].append((i, j, 1 + int(t in roles)))
                seen.add(t)
        df.update(seen)
    weight = {t: 1 + np.log((len(keys) + 1) / (1 + count)) for t, count in df.items()}
    return slots, weight


def leaders(n, bank, q):
    """Max over mentions before ranking reports. Keep earliest on exact ties."""
    slots, weight = bank
    actions = defaultdict(float)
    features = defaultdict(set)
    windows = defaultdict(float)
    for t in sorted(q):
        for i, j, kind in slots.get(t, ()):
            if kind:
                actions[i, j] += weight[t] * kind
                features[i, j].add(t)
            else:
                windows[i, j] += weight[t]

    def best(scores):
        result = np.zeros(n)
        choices = np.full(n, -1, dtype=int)
        for (i, j), v in scores.items():
            if v > result[i] or (v == result[i] and j < choices[i]):
                result[i] = v
                choices[i] = j
        return choices, result

    act, score = best(actions)
    start, ws = best(windows)
    return (
        act,
        score,
        np.maximum(start, 0),
        ws,
        [features.get((i, j), ()) for i, j in enumerate(act)],
    )


def rerank(walk, score):
    order = walk[np.argsort(-score[walk], kind="stable")]
    vote = rr(order)
    vote[score == 0] = 0
    priority = rr(walk) + 0.5 * vote
    return permute(
        walk[:24], walk[np.argsort(-priority[walk], kind="stable")]
    ), priority


def diversify(base, priority, topics, episode, cap=96):
    """Reward a new term or episode without excluding repeated observations."""
    # Future selections cannot score above 1.5 times their fixed priority.
    if len(base) <= 24:
        return base.copy()
    limit = min(cap, len(base))
    if limit <= 24:
        return base.copy()
    floor = priority[base[limit - 1]]
    pool = base[24:][priority[base[24:]] * 1.5 >= floor]
    left = priority[pool].copy()
    fresh = np.zeros(len(pool))
    postings = defaultdict(list)
    seen = set()
    for j in base[:24]:
        seen.update(topics[j])
    for idx, j in enumerate(pool):
        for t in sorted(topics[j]):
            if t not in seen:
                postings[t].append(idx)
    scale = np.array([1 / max(1, len(topics[j])) for j in pool])
    for t in sorted(postings):
        fresh[postings[t]] += 1
    seg = episode[pool]
    counts = np.bincount(episode[base[:24]], minlength=len(base))
    chosen = list(base[:24])
    for _ in range(limit - 24):
        gain = left * (1 + 0.25 * fresh * scale + 0.25 / (1 + counts[seg]))
        idx = int(np.argmax(gain))
        j = pool[idx]
        assert left[idx] > 0
        chosen.append(j)
        counts[episode[j]] += 1
        left[idx] = 0
        for t in sorted(topics[j]):
            if t in postings:
                fresh[postings.pop(t)] -= 1
    return permute(chosen, base)


def quote(text, frames, j, start, mode):
    if mode == "window":
        return start, min(len(text), start + 240), None
    if mode == "prefix":
        return 0, min(len(text), 240), None
    if j < 0:
        if mode == "bare":
            return 0, 0, None
        return start, min(len(text), start + 240), None
    lo, hi = bounds(text, frames[j], mode == "context")
    return lo, hi, j


def resolve(reader, i, bank, q, discussion):
    walk = reader.orders["walk"][i]
    episode = np.asarray([reader.episode[x] for x in reader.keys])
    act, score, start, window, topics = leaders(len(walk), bank, q)
    actions, priority = rerank(walk, score)
    spread = diversify(actions, priority, topics, episode)
    orders = {
        "walk": walk,
        "discussion": discussion,
        "windows": rerank(walk, window)[0],
        "actions": actions,
        "spread": spread,
    }
    return orders, act, start
