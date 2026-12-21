"""Read an immutable mention ledger. Only indicators from the prior study earn credit."""

import gzip
import hashlib
import json
from collections import Counter

from cover import signals

POLICIES = ("cover", "single", "event", "bound", "pinned")


def load(ledger, scope, docs, parents, vocab):
    result = {}
    with gzip.open(ledger / (scope + ".gz")) as stream:
        for line in stream:
            namespace, k, role, tick, parent, digest, items = json.loads(line)
            assert namespace == scope
            if k not in docs:
                continue
            assert k not in result and parent == parents.get(k)
            if parent is not None:
                assert parent in result
            doc = docs[k]
            assert role == doc["role"] and tick == doc.get("time_anchor")
            assert digest == hashlib.sha256(doc["content"].encode()).hexdigest()
            result[k] = project(items, vocab, scope)
    assert result.keys() == docs.keys()
    return result


def project(items, vocab, scope):
    selected = []
    for lo, hi, event, origin, mode, terms, details, hedge, neg, action in items:
        match = vocab.intersection(terms)
        if match:
            selected.append(
                (
                    (scope, tuple(event)),
                    (scope, tuple(origin)),
                    match,
                    [(kind, val, hedge, neg) for kind, val in details],
                )
            )
    return selected


def covers(required, offered, source):
    return all(
        any(
            e == other and (not source or root == other_root) and not bits & ~support
            for other, other_root, support in offered
        )
        for e, root, bits in required
    )


def masks_for(q, index, keys, movable):
    """Compile an obligation per matching movable body and grant it only to valid substitutes."""
    registry = {}

    def encode(tags):
        mask = 0
        for tag in tags:
            mask |= 1 << registry.setdefault(tag, len(registry))
        return mask

    by_doc = {}
    base = {}
    reward = 0
    for k in keys:
        total = 0
        entries = []
        for e, root, terms, details in index[k]:
            if terms.isdisjoint(q[0]):
                continue
            fields, values = signals(q, [(terms, details)])
            credit = encode(fields)
            reward |= credit
            bitset = credit | encode(values)
            total |= bitset
            entries.append((e, root, bitset))
        by_doc[k] = entries
        base[k] = total
    masks = {a: base.copy() for a in POLICIES}
    stats = Counter()
    for offset, old in enumerate(sorted(movable)):
        if not base[old]:
            stats["unmatched"] += 1
            continue
        bit = 1 << (len(registry) + offset)
        stats["matched"] += 1
        for a in POLICIES[1:]:
            masks[a][old] |= bit
        found = set()
        for k, fields in base.items():
            if old == k or base[old] & ~fields:
                continue
            masks["single"][k] |= bit
            found.add("single")
            if not covers(by_doc[old], by_doc[k], False):
                continue
            masks["event"][k] |= bit
            found.add("event")
            if covers(by_doc[old], by_doc[k], True):
                masks["bound"][k] |= bit
                found.add("bound")
        stats.update(found)
    return masks, reward, stats
