"""Rank registered aliases within one permitted utterance. Keep the full hit list."""

from collections import defaultdict


def prefer(hits, spans):
    # An exact enclosing name must (a) cover every recorded occurrence,
    # (b) be unique, (c) share its entity with each inner name.
    keys = defaultdict(set)
    for name, key in hits:
        keys[name].add(key)
    if len(keys) < 2 or any(len(spans.get(x, ())) != 1 for x in keys):
        return hits
    for name, ids in keys.items():
        if len(ids) != 1:
            continue
        lo, hi = spans[name][0]
        if all(
            ids <= targets
            and lo <= spans[x][0][0]
            and spans[x][0][1] <= hi
            and (x == name or (lo, hi) != spans[x][0])
            for x, targets in keys.items()
        ):
            return [[name, next(iter(ids))]]
    return hits
