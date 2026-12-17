"""Matched search budgets. Each scope supplies three independently ranked lists."""
from itertools import zip_longest


def interleave(lists):
    return list(dict.fromkeys(i for row in zip_longest(*lists) for i in row if i is not None))


def pools(raw, lengths, offset):
    if len(lengths) != 10 or len(raw) != 11 or min(lengths) < 1:
        raise ValueError("expected a thread and ten sections")
    queues = []
    start = 0
    for i, channels in enumerate(raw):
        end = sum(lengths) if i == 0 else start + lengths[i-1]
        depth = 4 if i else 40
        if len(channels) != 3 or any(len(h) > depth or len(set(h)) != len(h)
                                     or any(k < start or k >= end for k in h) for h in channels):
            raise ValueError("off-scope, duplicate or over-depth result")
        queues.append(interleave(channels))
        if i:
            start = end
    whole, parts = queues[0], queues[1:]
    first = offset % len(parts)
    scoped = interleave(parts[first:] + parts[:first])
    k = min(len(whole), len(scoped))
    return (whole, scoped), (whole[:k], scoped[:k])
