"""Budgeted episode selection. Input has costs and ranks only, never labels."""
from itertools import chain, zip_longest


def weave(a, b):
    return (i for pair in zip_longest(a, b) for i in pair if i is not None)


def fit(order, costs, budget):
    """A turn consumes its full cost once. An oversized turn cannot block later ones."""
    if budget < 0 or any(type(c) is not int or c <= 0 for c in costs):
        raise ValueError("invalid text budget or turn cost")
    result = set()
    for i in order:
        if not 0 <= i < len(costs):
            raise ValueError("turn outside conversation")
        if i not in result and costs[i] <= budget:
            result.add(i)
            budget -= costs[i]
    return sorted(result)


def candidates(costs, lengths, ranked, budget=20_000):
    """Compare fixed allocation policies on a single authorized conversation."""
    n = len(costs)
    if sum(lengths) != n or any(type(k) is not int or k <= 0 for k in lengths):
        raise ValueError("invalid session partition")
    if len(ranked) != len(set(ranked)) or any(not 0 <= i < n for i in ranked):
        raise ValueError("invalid ranked positions")
    rank = {pos: r for r, pos in enumerate(ranked)}
    sections = []
    start = 0
    for size in lengths:
        sections.append(range(start, start + size))
        start += size

    def control():
        return weave(range(n), ranked)

    def reserve(parts, count, by_rank=True):
        # Stable sort leaves unranked messages in chronological order.
        queues = [sorted(s, key=lambda i: rank.get(i, n)) if by_rank else s for s in parts]
        return (s[j] for j in range(count) for s in queues if j < len(s))

    def best(s):
        return min(rank.get(i, n) for i in s)

    blocks = [range(i*n//20, (i+1)*n//20) for i in range(20)]
    orders = {"early_ranked": control(), "rank_first": chain(ranked, range(n))}
    for k in (2, 1, 4):
        orders[f"section_{k}"] = chain(reserve(sections, k), control())
    orders["openers"] = chain(reserve(sections, 2, False), control())
    orders["equal_20"] = chain(reserve(blocks, 1), control())
    orders["best_session"] = chain.from_iterable(sorted(sections, key=best))
    # Round-robin across early positions, then use the remaining chronology.
    orders["early_rounds"] = chain(weave(reserve(sections, 10, False), ranked), range(n))
    return {key: fit(order, costs, budget) for key, order in orders.items()}
