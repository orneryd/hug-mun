"""Pair hybrid and dense lists with independently chosen focused keyword lists."""

import sys
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "embeddings"))
import compare as prior_study

MODELS = prior_study.MODELS
STUDY = prior_study.STUDY

OUTPUT = STUDY.parent / "feedback"
DEPTHS = (35, 40)


def budget(main, donor, depth):
    if depth == "shared":
        return 3, 120
    extra = int(main != donor)
    return 3 + extra, 80 + depth + 5 * extra


def merge(row, size, sensitivity=False):
    prior = prior_study.pools(row, size)
    original = len(prior["mini", "feedback"])
    channels = row["hits"]
    merged = {}
    models = ("mini", "m3") if sensitivity else MODELS
    for main, donor, depth in product(models, models, (40,) if sensitivity else DEPTHS):
        hybrid, _, dense, _ = channels[main]
        keywords = channels[donor][3]
        if len(dense) != 40:
            raise ValueError("missing vector ranks")
        merged[main, donor, depth] = prior_study.interleave([hybrid, keywords, dense[:depth]])
        if sensitivity and main != donor:
            merged[main, donor, "shared"] = prior_study.interleave(
                [hybrid, keywords, channels[donor][2]]
            )
    cap = min(original, min(map(len, merged.values())))
    for m in models:
        if merged[m, m, 40][:original] != prior[m, "feedback"]:
            raise ValueError("historical candidates changed")
    return original, {k: v[:cap] for k, v in merged.items()}


def select(row, feature, order, sensitivity=False):
    costs = feature["costs"]
    original, arms = merge(row, len(costs), sensitivity)
    if len(order) != len(set(order)) or set(order) != set().union(*arms.values()):
        raise ValueError("incomplete or repeated reranker positions")
    shared = set(order).intersection(row["order"])
    if [p for p in order if p in shared] != [p for p in row["order"] if p in shared]:
        raise ValueError("relative ranks changed")
    cache = {}
    plans = {}
    for key, positions in arms.items():
        keep = frozenset(positions)
        if keep not in cache:
            ranked = [p for p in order if p in keep]
            cache[keep] = {
                "matched": ranked,
                "ranked": prior_study.fit(ranked, costs, 20000),
                "packed": prior_study.candidates(costs, feature["lengths"], ranked)["early_rounds"],
            }
        plans[key] = cache[keep]
    return original, plans
