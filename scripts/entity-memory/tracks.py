"""Per-key continuation, isolated within a single conversation and read snapshot."""

from collections import defaultdict

import numpy as np
from state import recurrent


def states(vectors, groups):
    by_key = defaultdict(list)
    assert len(vectors) == len(groups)
    for i, k in enumerate(groups):
        if k is not None:
            by_key[k].append(i)
    result = np.array(vectors, copy=True)
    for rows in by_key.values():
        if len(rows) > 1:
            result[rows] = recurrent(vectors[rows], True)
    return result
