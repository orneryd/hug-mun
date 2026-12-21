"""Same-snapshot association candidates. Source exposure is separate from scoring."""

import math
from collections import defaultdict

import numpy as np
from scipy import sparse
from timeline_axes import keywords


def tokens(text):
    return {x for x in keywords(text) if x.isalpha()}


def rotation(groups):
    slots = defaultdict(list)
    for i, g in enumerate(groups):
        slots[g].append(i)
    order = list(range(len(groups)))
    for seq in slots.values():
        for p, i in enumerate(seq):
            order[i] = seq[(p + 1) % len(seq)]
    return order


def matrix(docs, n):
    index = defaultdict(list)
    for i, terms in enumerate(docs):
        for w in sorted(terms):
            index[w].append(i)
    keep = sorted(w for w, lst in index.items() if 2 <= len(lst) <= max(2, n // 5))
    indices = []
    offsets = [0]
    for w in keep:
        indices.extend(index[w])
        offsets.append(len(indices))
    arr = sparse.csr_matrix(
        (np.ones(len(indices)), indices, offsets), shape=(len(keep), n)
    )
    return arr, keep, index


def associations(users, replies, groups, permutation):
    n = len(users)
    assert len(groups) == n == len(replies) and sorted(permutation) == list(range(n))
    assert all(groups[i] == groups[j] for i, j in enumerate(permutation))
    # Each side contributes only presence in a specific report, not frequency.
    u, uk, up = matrix(users, n)
    a, ak, ap = matrix((replies[j] - users[i] for i, j in enumerate(permutation)), n)
    cross = (a @ u.T).tocoo()
    ax = np.diff(a.indptr)[cross.row]
    ux = np.diff(u.indptr)[cross.col]
    count = cross.data
    passes = (count >= 2) & (count * n >= 3 * ax * ux) & (count**2 >= 0.01 * ax * ux)
    candidates = defaultdict(list)
    for ai, ui, c in zip(
        cross.row[passes], cross.col[passes], count[passes], strict=True
    ):
        term, word = ak[ai], uk[ui]
        if term == word:
            continue
        strength = float(c) / math.sqrt(len(ap[term]) * len(up[word]))
        candidates[term].append((-strength, word))
    result = {}
    for term in sorted(candidates):
        seen = set(ap[term])
        for neg, word in sorted(candidates[term]):
            witnesses = [(i, permutation[i]) for i in up[word] if i in seen]
            if len({groups[i] for i, _ in witnesses}) < 2:
                continue
            bucket = result.setdefault(term, [])
            bucket.append([word, -neg, witnesses])
            if len(bucket) == 2:
                break
    return result


def support(witnesses, groups, source):
    chosen = {}
    for i, j in witnesses:
        if groups[i] != groups[source]:
            chosen.setdefault(groups[i], (i, j))
            if len(chosen) == 2:
                return list(chosen.values())
    return []


def proposals(links, groups, source, wanted, found):
    for term in sorted(wanted - found):
        for word, score, witnesses in links.get(term, []):
            if word in wanted or word not in found:
                continue
            witnesses = support(witnesses, groups, source)
            if witnesses:
                yield term, word, score, witnesses
