"""Read-only scores over verified NEXT chains, in receipt order."""

import numpy as np


def rolling(values, hops):
    if hops < 0:
        raise ValueError("hops must be nonnegative")
    i = np.arange(len(values))
    hi = np.minimum(i + hops + 1, len(values))
    lo = np.maximum(i - hops, 0)
    cumulative = np.r_[0.0, np.cumsum(values, dtype=np.float64)]
    return (cumulative[hi] - cumulative[lo]) / (hi - lo)


def windows(keys, similarity, reached):
    support = np.array([k in reached for k in keys], dtype=np.float64)
    local = (similarity + rolling(similarity, 3)) / 2
    broad = (similarity + rolling(similarity, 12)) / 2
    # Two separately reached reports in the neighborhood give one bounded vote.
    votes = np.convolve(np.pad(support, 3), np.ones(7), mode="valid") >= 2
    return {
        "Single": similarity,
        "Local": local,
        "Broad": broad,
        "GuidedLocal": local + votes * np.std(similarity),
    }
