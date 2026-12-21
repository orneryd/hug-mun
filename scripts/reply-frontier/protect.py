"""Score only exact reply neighbors. Protect the baseline without using labels."""

from collections import Counter


def trade(candidates, removable, score, fees, spare, cap):
    """Commit a swap only if all displacements together cost less in score."""
    weakest = sorted(removable, key=lambda k: (score[k], k))
    taken = []
    cursor = 0
    stats = Counter()
    for k in candidates:
        if fees[k] > cap:
            stats["cap"] += 1
            continue
        j = cursor
        space = spare
        loss = 0
        while space < fees[k] and j < len(weakest) and loss < score[k]:
            old = weakest[j]
            space += fees[old]
            loss += score[old]
            j += 1
        if loss >= score[k]:
            stats["value"] += 1
            continue
        if space < fees[k]:
            stats["space"] += 1
            continue
        cursor = j
        taken.append(k)
        cap -= fees[k]
        spare = space - fees[k]
    removed = weakest[:cursor]
    assert not taken or sum(score[k] for k in taken) > sum(score[k] for k in removed)
    return taken, removed, stats


def votes(order):
    return {k: 10**9 // (25 + i) for i, k in enumerate(order)}
