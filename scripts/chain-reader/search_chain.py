"""Shared candidate graph. Scores and transitions are retrieval leads only."""

import re

import numpy as np
from scipy import sparse

WORDS = re.compile(r"[^\W_]{2,}", re.UNICODE)


def terms(text):
    return set(WORDS.findall(text.casefold()))


def incidence(groups, n):
    rows = []
    cols = []
    for i, group in enumerate(groups):
        for j in sorted(set(group)):
            rows.append(j)
            cols.append(i)
    return sparse.csr_matrix((np.ones(len(rows)), (rows, cols)), shape=(n, len(groups)))


def vocabulary(users, replies, questions):
    n = len(users)
    assert n == len(replies)
    vocab = {}

    def build(lines, extend):
        indexes = []
        offsets = [0]
        for text in lines:
            for word in sorted(terms(text)):
                if extend or word in vocab:
                    indexes.append(vocab.setdefault(word, len(vocab)))
            offsets.append(len(indexes))
        return indexes, offsets

    arrays = [build(users, True), build(replies, True), build(questions, False)]

    def csr(pair):
        idx, offsets = pair
        return sparse.csr_matrix(
            (np.ones(len(idx)), idx, offsets), shape=(len(offsets) - 1, len(vocab))
        )

    u, a, q = map(csr, arrays)
    both = u.maximum(a)
    df = np.asarray(both.sum(axis=0)).ravel()
    weight = np.log((n + 1) / (1 + df))
    # A report can pass a query to another report only via a shared term.
    shared = both[:, (df >= 2) & (df <= max(2, n * 0.08))]

    def match(x):
        weighted = x.multiply(weight)
        length = np.sqrt(np.asarray(weighted.power(2).sum(axis=1)).ravel())
        return (weighted @ q.multiply(weight).T).toarray() / np.maximum(
            length[:, None], 1.0
        )

    return match(u), match(a), shared


def normalize(scores):
    return scores / np.maximum(scores.sum(axis=0, keepdims=True), 1e-15)


def transition(edges):
    # Each occupied vertex distributes one unit uniformly. Isolates stay put.
    d = np.asarray(edges.sum(axis=1)).ravel()
    f = np.asarray(edges.sum(axis=0)).ravel()
    back = edges.multiply(1 / np.maximum(1, f)[None, :]).tocsr()
    forward = edges.T.multiply(1 / np.maximum(1, d)[None, :]).tocsr()

    def move(x):
        y = back @ (forward @ x)
        y[d == 0] = x[d == 0]
        return y

    return move


def propagate(seed, terms, episodes, adjacent, rounds=4):
    word, block, near = map(transition, (terms, episodes, adjacent))
    x = seed
    for _ in range(rounds):
        x = 0.55 * seed + 0.45 * (0.50 * word(x) + 0.30 * block(x) + 0.20 * near(x))
    assert np.allclose(x.sum(axis=0), seed.sum(axis=0))
    return x


def ranks(scores):
    return np.argsort(-scores.T, axis=1, kind="stable")


def permute(prefix, order):
    keep = dict.fromkeys(prefix)
    keep.update(dict.fromkeys(order))
    assert len(keep) == len(order)
    return np.fromiter(keep, dtype=np.int32)


def guided(scores):
    order = ranks(scores)
    weight = np.empty_like(scores, dtype=float)
    weight[order, np.arange(len(order))[:, None]] = (
        1 / (15 + np.arange(scores.shape[0])) ** 2
    )
    return normalize(weight)


def isolate(seed, edges, rounds=4):
    move = transition(edges)
    x = seed
    for _ in range(rounds):
        x = 0.55 * seed + 0.45 * move(x)
    return x
