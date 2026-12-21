"""Evidence obligations for a frozen history. Nothing here promotes a claim."""

import re
from collections import defaultdict

from cursor import wire
from read_slot import words

CUE = re.compile(
    r"\b(?:correction|retract(?:ed|ing)?|withdraw(?:n|ing)?|mistaken|misstated|reschedul(?:ed|ing)|cancel(?:l?ed|l?ing)|no longer|i was wrong|i meant|actually)\b",
    re.IGNORECASE,
)
QUAL = re.compile(
    r"\b(?:unless|except|however|but|if|allegedly|apparently|instead|possibly|uncertain)\b",
    re.IGNORECASE,
)
ARMS = ("ordinary", "disputes", "review", "patch", "guided")
PAGE = 4096


def revision_links(keys, episode, docs):
    """Previous eight same-episode reports. Never resolve aliases or apply a change."""
    links = defaultdict(set)
    flags = {}
    vocab = {}
    for i, k in enumerate(keys):
        text = docs[k]["content"]
        if not CUE.search(text):
            continue
        flags[k] = 1
        if k not in vocab:
            vocab[k] = words(text)
        previous = []
        for j in range(i - 1, max(-1, i - 9), -1):
            u = keys[j]
            if episode[k] != episode[u]:
                continue
            if u not in vocab:
                vocab[u] = words(docs[u]["content"])
            overlap = len(vocab[k] & vocab[u])
            if overlap >= 2 or j == i - 1:
                previous.append((-overlap, -j, u))
        if previous:
            u = min(previous)[2]
            links[k].add(u)
            links[u].add(k)
    return {k: sorted(v) for k, v in links.items()}, len(flags)


def components(graph):
    clusters = {}
    for k in graph:
        if k in clusters:
            continue
        todo = [k]
        found = set()
        while todo:
            x = todo.pop()
            if x not in found:
                found.add(x)
                assert all(x in graph[y] for y in graph[x])
                todo.extend(graph[x])
        ids = tuple(sorted(found))
        for x in ids:
            clusters[x] = ids
    return clusters


def required(keys, parents, groups):
    return {groups[p] for k in keys if (p := parents.get(k, k)) in groups}


def outside(text, span, actions):
    l, r = span
    omitted = [a for a in actions if not l <= a[2] < a[3] <= r]
    rest = text[:l] + " " + text[r:]
    return (
        bool(CUE.search(rest)),
        bool(QUAL.search(rest)) or any("modal_cue" in a[7] for a in omitted),
        len(omitted),
    )


def restore(row, span):
    """Receipt metadata and middle quote are already present on the same immutable snapshot."""
    k, text = row[0], row[3]
    l, r = span
    assert 0 <= l < r <= len(text)
    payload = wire([k, "complete", l, r, text[:l], text[r:]])
    return payload


def join(k, span, quote, record):
    key, tag, l, r, left, right = record
    if (
        key != k
        or tag != "complete"
        or [l, r] != span
        or len(left) != l
        or len(quote) != r - l
    ):
        raise ValueError("source mismatch")
    return left + quote + right


def inspect(first, parents, groups, links, docs, actions):
    partial = {k: span for k, _, span in first if span}
    seen = {k for k, _, _ in first}
    full = seen - partial.keys()
    need = required(seen, parents, groups)
    related = sorted(
        {
            tuple(sorted((p, t)))
            for k in seen
            for p in [parents.get(k, k)]
            for t in links.get(p, ())
        }
    )
    gaps = {
        k: outside(docs[k]["content"], span, actions.get(k, ()))
        for k, span in partial.items()
    }
    return partial, full, need, related, gaps


def plan(state, rank, parents, groups, fees, patches, arm, limit=PAGE, promote=()):
    partial, full, need, related, gaps = state
    missing = {x for c in need for x in c} - full
    other = {x for pair in related for x in pair} - full

    # Order by the existing guided position, never by external reference ID.
    def priority(x):
        return rank[x], x

    flagged = sorted(
        partial, key=lambda x: (tuple(-int(v) for v in gaps[x]), priority(x))
    )
    extra = []
    if arm != "ordinary":
        extra += sorted(missing, key=priority)
    if arm in ("review", "patch"):
        extra += sorted(other, key=priority) + flagged

    if arm == "guided":
        extra.extend(promote)

    def header(done):
        exposed = need | required(done, parents, groups)
        pending = sorted({x for c in exposed for x in c} - full - set(done))
        status = "need_sources" if pending else "disputed" if exposed else "unverified"
        return [
            status,
            pending,
            related if arm in ("review", "patch") else [],
            sorted(partial.keys() - set(done)),
        ]

    start = header([])
    if len(wire(start)) > limit:
        return {"more": [], "cost": len(wire(["overflow"])), "header": ["overflow"]}
    left = limit - len(wire(start))
    added = []
    spent = 0
    for k in dict.fromkeys(extra + list(rank)):
        if k in full:
            continue
        price = min(fees[k], patches[k]) if arm == "patch" and k in patches else fees[k]
        if price > left:
            continue
        # Recheck the cost when opening another previously unseen dispute.
        if parents.get(k, k) in groups:
            header_size = len(wire(header(added + [k])))
            if spent + price + header_size > limit:
                continue
            left = limit - spent - header_size
        added.append(k)
        left -= price
        spent += price
        if left < 16:
            break
    output = header(added)
    cost = spent + len(wire(output))
    assert cost <= limit
    return {"more": added, "cost": cost, "header": output}
