"""Compare whole connected records within one reader snapshot."""

import hashlib
import random
from collections import defaultdict
from itertools import pairwise

RADII = (2, 4, 8, 16)
REPEATS = 16
COMPARE = ("swapped", "byte_equal", "blind")


def windows(sections, hits, radius=1):
    if radius < 0:
        raise ValueError("negative radius")
    full = set()
    span = set()
    pad = set()
    for ids in sections:
        at = [j for j, k in enumerate(ids) if k in hits]
        if at:
            full.update(ids)
            span.update(ids[at[0] : at[-1] + 1])
            pad.update(ids[max(0, at[0] - radius) : at[-1] + 1 + radius])
    return full, span, pad


def components(scope, paths, base):
    """Connected groups after protecting base. Paths through protected rows still bind."""
    extra = defaultdict(list)
    for stream in paths:
        for a, b in pairwise(stream):
            extra[a].append(b)
            extra[b].append(a)
    seen = set()
    for k in sorted(scope.ids):
        if k in seen:
            continue
        stack = [k]
        seen.add(k)
        group = set()
        while stack:
            a = stack.pop()
            if a not in base:
                group.add(a)
            for b in [t for t, _ in scope.edges.get(a, ())] + extra.get(a, []):
                if b not in seen:
                    seen.add(b)
                    stack.append(b)
        if group:
            yield frozenset(group)


def balanced(deltas):
    """Choose a zero-sum subset. A deterministic witness, not maximum cardinality."""
    # Start with negative changes included. Toggling a change adds its magnitude.
    target = sum(-d for d in deltas if d < 0)
    mask = (1 << (target + 1)) - 1
    states = [1]
    for d in deltas:
        states.append((states[-1] | (states[-1] << abs(d))) & mask)
    selected = []
    for j in reversed(range(len(deltas))):
        d = deltas[j]
        stay = bool((states[j] >> target) & 1)
        flip = target >= abs(d) and bool((states[j] >> (target - abs(d))) & 1)
        if flip and (d >= 0 or not stay):
            target -= abs(d)
            if d >= 0:
                selected.append(j)
        else:
            assert stay
            if d < 0:
                selected.append(j)
    assert target == 0 and sum(deltas[j] for j in selected) == 0
    return selected


def controls(scope, paths, base, broad, fees, key, bundles=None):
    if not base <= broad <= scope.ids:
        raise ValueError("invalid scope")
    rng = random.Random(hashlib.sha256(key.encode()).digest())
    groups = defaultdict(lambda: ([], []))
    for g in components(scope, paths, base) if bundles is None else bundles:
        if g & broad and not g <= broad:
            raise ValueError("split group")
        groups[len(g)][int(not g <= broad)].append(g)
    blind = set(base)
    swap = set(broad)
    exact = set(broad)
    disjoint = set(base)
    outside = set(base)

    def cost(g):
        return sum(fees[k] for k in g)

    for n, (inside, other) in sorted(groups.items()):
        rng.shuffle(inside)
        rng.shuffle(other)
        for g in rng.sample(inside + other, len(inside)):
            blind.update(g)
        count = min(len(inside), len(other))
        pairs = list(
            zip(
                sorted(inside[:count], key=cost),
                sorted(other[:count], key=cost),
                strict=True,
            )
        )
        for g, h in pairs:
            disjoint.update(g)
            outside.update(h)
            swap.difference_update(g)
            swap.update(h)
        rng.shuffle(pairs)
        for start in range(0, count, 64):
            block = pairs[start : start + 64]
            delta = [cost(h) - cost(g) for g, h in block]
            for j in balanced(delta):
                g, h = block[j]
                exact.difference_update(g)
                exact.update(h)
    assert disjoint & outside == base and len(disjoint) == len(outside)
    assert len(swap) == len(exact) == len(blind) == len(broad) and cost(exact) == cost(
        broad
    )
    return {
        "swapped": swap,
        "byte_equal": exact,
        "blind": blind,
        "topic_only": disjoint,
        "other_only": outside,
    }
