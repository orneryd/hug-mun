"""Reopen exact statement addresses. Clipped text can guide search but cannot authorize a fact."""

import math
from collections import Counter, defaultdict

from operation_router import fragment
from operation_router_dense import label, restore_compact
from span_read import LIMIT, bag


def aligned(lo, hi, a, b, body, clip):
    return (
        0 <= lo <= a < b <= hi
        and len(body) == hi - lo
        and body[a - lo : b - lo] == clip
    )


def cost(k, span, part):
    _, a, b = part
    return len(label(k, span[0] + a, span[0] + b)) + b - a + 1


def address(k, idx, bank):
    return k, idx, 0, len(bank[k][idx][2])


def candidates(bank, ptr, q, order):
    """Use only the short excerpts, query and prior retrieval order to choose addresses."""
    words = bag(q)
    options = {
        (k, i): (a, b, bag(bank[k][i][2][a:b])) for k, v in ptr.items() for i, a, b in v
    }
    df = Counter(w for _, _, ws in options.values() for w in ws)
    rank = {k: i for i, k in enumerate(order)}
    weights = {
        w: math.log((len(options) + 1) / (count + 0.5)) for w, count in df.items()
    }

    def score(item):
        k, _ = item
        _, _, ws = options[item]
        match = sum(weights[w] for w in sorted(ws & words))
        return match + 2 / (1 + rank[k] / 16)

    ordered = sorted(options, key=lambda item: (-score(item), rank[item[0]], item[1]))
    return [(k, i, *options[k, i][:2]) for k, i in ordered]


def finalize(rows):
    out = defaultdict(list)
    for k, i, a, b in rows:
        out[k].append((i, a, b))
    return {k: sorted(out[k]) for k in sorted(out, key=lambda key: int(key[1:]))}


def choose(bank, ranked):
    """Freeze identical candidates for both sides of the reader experiment."""
    chosen = []
    seen = set()
    remaining = LIMIT
    for row in ranked:
        k, i, _, _ = row
        if k in seen:
            continue
        width = cost(k, bank[k][i], address(k, i, bank)[1:])
        if width <= remaining:
            remaining -= width
            seen.add(k)
            chosen.append(row)
            if len(seen) == 24:
                break
    return chosen


def packet(bank, ranked, chosen, q, verified):
    """Restore a fixed set of complete statements and compare two residual allocations."""
    full = []
    for k, i, a, b in chosen:
        body = verified[k, i, a, b]
        assert body == bank[k][i][2]
        full.append((k, i, 0, len(body)))
    fixed = finalize(full)
    used = restore_compact(bank, fixed)[0]
    keep = set(chosen)
    pending = [x for x in ranked if x not in keep]
    output = {"short24": finalize(chosen), "full24": fixed}
    remaining = LIMIT - used
    greedy = full.copy()
    for row in pending:
        k, i, *_ = row
        n = cost(k, bank[k][i], row[1:])
        if n <= remaining:
            greedy.append(row)
            remaining -= n
    output["ranked"] = finalize(greedy)
    remaining = LIMIT - used
    # Preserve breadth. Allocate each unrepresented report one slice before extras.
    seen = set(fixed)
    primary = []
    extra = []
    for row in pending:
        k = row[0]
        if k in seen:
            extra.append(row)
        else:
            primary.append(row)
            seen.add(k)
    broad = full.copy()
    for j, (k, i, a, b) in enumerate(primary + extra):
        span = bank[k][i]
        cap = remaining // max(1, len(primary) - j)
        n = cost(k, span, (i, a, b))
        if n > cap:
            room = cap - len(label(k, span[1], span[1])) - 1
            if room < 6:
                continue
            u, v = fragment(span[2][a:b], room, bag(q))
            if v <= u:
                continue
            a, b = a + u, a + v
            n = cost(k, span, (i, a, b))
        assert 0 < n <= cap
        remaining -= n
        broad.append((k, i, a, b))
    output["spread"] = finalize(broad)
    return output
