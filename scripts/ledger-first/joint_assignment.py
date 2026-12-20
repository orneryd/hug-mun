"""Maximum-size bipartite assignment with a separate feasibility certificate."""

from collections import defaultdict

import numpy as np
from scipy.optimize import linear_sum_assignment


def solve(weights, left, right):
    """Only keys in weights are permitted. Vertex order breaks residual ties."""
    left = list(left)
    right = list(right)
    index = {v: i for i, v in enumerate(left)}
    columns = {v: i for i, v in enumerate(right)}
    n = len(left)
    assert len(index) == n and len(columns) == len(right)
    matrix = np.zeros((n, len(right) + n))
    for (a, b), quality in weights.items():
        assert 0 <= quality <= 1
        matrix[index[a], columns[b]] = n + 1 + quality
    rows, cols = linear_sum_assignment(matrix, maximize=True)
    return {
        left[i]: right[j] for i, j in zip(rows, cols, strict=True) if matrix[i, j] > 0
    }


def cover(edges, match):
    """Alternate unused and used edges from unmatched left endpoints."""
    neighbors = defaultdict(set)
    for a, b in edges:
        neighbors[a].add(b)
    rev = {b: a for a, b in match.items()}
    assert len(rev) == len(match) and set(match.items()) <= set(edges)
    reached = set(neighbors) - match.keys()
    todo = list(reached)
    touched = set()
    while todo:
        a = todo.pop()
        for b in neighbors[a] - touched:
            touched.add(b)
            assert b in rev, "augmenting path"
            if rev[b] not in reached:
                reached.add(rev[b])
                todo.append(rev[b])
    left = set(neighbors) - reached
    assert len(left) + len(touched) == len(match)
    assert all(a in left or b in touched for a, b in edges)
    return sorted(left), sorted(touched)


def certificate(weights, match):
    return [sorted(weights), [sorted(match.items()), cover(weights, match)]]


def forced(weights, left, right, match, checks):
    """Every maximum-size assignment uses each returned edge."""
    necessary = {}
    for a, b in match.items():
        smaller = weights.copy()
        del smaller[a, b]
        other = solve(smaller, left, right)
        checks.append(certificate(smaller, other))
        if len(other) < len(match):
            necessary[a] = b
    return necessary


def greedy(options):
    assigned = {}
    used = set()
    for i, choices in enumerate(options):
        for choice in choices:
            if choice not in used:
                assigned[i] = choice
                used.add(choice)
                break
    return assigned
