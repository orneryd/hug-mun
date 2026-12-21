"""Question-conditioned coverage. An observed value is a lead, never a truth flag."""

import re
from collections import Counter
from itertools import combinations

from contribution import TOKEN, features
from local_score import parts

NEG = re.compile(
    r"\b(?:no|not|never|without|neither|nor|cannot|\w+n['’]t)\b", re.IGNORECASE
)


def project(text, vocabulary):
    """Restrict the cached clause index to the union of the history's query terms."""
    result = []
    for clause in parts(text):
        tokens = vocabulary.intersection(TOKEN.findall(clause.lower()))
        if tokens:
            f = features(clause)
            details = (
                ()
                if f.asks
                else tuple(
                    (kind, val, f.qualified, bool(NEG.search(clause)))
                    for kind, val in f.details
                )
            )
            result.append((tokens, details))
    return result


def signals(q, index):
    words, wants = q
    fields, values = set(), set()
    for tokens, details in index:
        match = tokens & words
        if not match:
            continue
        fields.update(("word", t) for t in match)
        fields.update(("pair", a, b) for a, b in combinations(sorted(match), 2))
        for kind, val, hedged, negative in details:
            if kind in wants:
                for t in match:
                    fields.add(("slot", t, kind))
                    values.add(("value", t, kind, val, hedged, negative))
    return fields, values


def masks(q, index, keys):
    """One bit per field or alternative. Only field bits earn ranking credit."""
    ids = {}

    def encode(signals):
        bits = 0
        for tag in signals:
            bits |= 1 << ids.setdefault(tag, len(ids))
        return bits

    data = {}
    reward = 0
    for k in keys:
        fields, values = signals(q, index[k])
        terms = encode(fields)
        reward |= terms
        data[k] = terms | encode(values)
    return data, reward


def union(keys, m):
    bits = 0
    for k in keys:
        bits |= m[k]
    return bits


def refunds(movable, m, available, need, guard):
    """Try low-ranked bodies first. Check each tentative removal against all survivors."""
    if need <= 0:
        return []
    suffix = [0]
    for k, fee in reversed(movable):
        suffix.append(suffix[-1] | m[k])
    retained = available
    dropped = []
    for i, (k, fee) in enumerate(movable):
        if guard and m[k] & ~(retained | suffix[len(movable) - 1 - i]):
            retained |= m[k]
            continue
        dropped.append(k)
        need -= fee
        if need <= 0:
            return dropped
    return None


def select(
    fixed,
    movable,
    candidates,
    m,
    reward,
    rank,
    fees,
    free,
    cap,
    *,
    guard=True,
    rank_only=False,
):
    """Recompute marginal coverage after each accepted change. Additions are pinned."""
    stats = Counter()
    pinned = union(fixed, m)
    left = sorted(movable, key=lambda k: (rank[k], k))
    start = covered = pinned | union(left, m)
    pending = set(candidates)
    take, drop = [], []
    while pending:
        gains = {k: (m[k] & reward & ~covered).bit_count() for k in pending}
        if not take:
            stats["with_gain"] = sum(v > 0 for v in gains.values())
            stats["no_gain"] = int(not any(gains.values()))
        if rank_only:
            queue = sorted(pending, key=lambda k: (-rank[k], k))
        else:
            queue = sorted(
                (k for k, n in gains.items() if n),
                key=lambda k: (-gains[k] / fees[k], -rank[k], k),
            )
        payable = [(k, fees[k]) for k in left]
        for k in queue:
            if fees[k] > cap:
                stats["cap"] += 1
                continue
            gone = refunds(payable, m, pinned | m[k], fees[k] - free, guard)
            if gone is None:
                stats["blocked"] += 1
                continue
            if rank_only and sum(rank[j] for j in gone) >= rank[k]:
                stats["rank"] += 1
                continue
            free += sum(fees[j] for j in gone) - fees[k]
            cap -= fees[k]
            pending.remove(k)
            left = [j for j in left if j not in gone]
            pinned |= m[k]
            after = pinned | union(left, m)
            assert not guard or (covered & ~after) == 0
            assert rank_only or (after & reward & ~covered)
            assert free >= 0 and cap >= 0
            covered = after
            take.append(k)
            drop.extend(gone)
            break
        else:
            break
    stats.update(
        before=(start & reward).bit_count(),
        added_fields=(covered & reward & ~start).bit_count(),
        lost_fields=(start & reward & ~covered).bit_count(),
        lost_values=(start & ~reward & ~covered).bit_count(),
        lost_any=int(bool(start & ~covered)),
    )
    return take, drop, stats
