"""Keep direct quotes fixed. Only expansion eligibility and tie-breaks vary."""

import sys
from pathlib import Path

from chain_read import ranker
from frame_reader import compare, graphs, prepare_pairs, reuse
from frame_results import score_pairs
from reader import load


def sources(scope, work, chain, alias, prior, frames, intent=False):
    base, extra = graphs(scope, chain, alias, prior, frames, ("event",))
    for arm in ("occur", "intent") if intent else ("occur",):
        extra[arm] = load(work / arm / "stores" / scope / "paths.json")
    return base, extra, load(work / "occur" / "stores" / scope / "signals.json")


def candidates(base, extra, signals, hits, text):
    paths, arms = compare(base, extra, hits, text)
    direct, neighbor = arms["occur"]
    original = ranker(paths, text)

    def priority(k, impact):
        overlap, *rest = original(k)
        outcome, change = signals.get(k, ("unknown", "unknown"))
        return (overlap, outcome == "unknown", impact and change == "unknown", *rest)

    for arm in ("outcome", "full"):
        arms[arm] = (
            direct,
            sorted(neighbor, key=lambda k, arm=arm: priority(k, arm == "full")),
        )
    return paths, arms


def trial(stage, work, chain, alias, prior, frames, target):
    def select(scope, hits, text):
        return candidates(
            *sources(scope, work, chain, alias, prior, frames), hits, text
        )

    def lookup(scope):
        (lit, prev, latest, _), extra, _ = sources(
            scope, work, chain, alias, prior, frames
        )
        return extra["occur"] | extra["event"] | latest | prev | lit

    if stage == "prepare":
        prepare_pairs(work, frames, target, ("event", "full"), select)
    elif stage == "results":
        score_pairs(work, target, "event-frames", "event", "full", lookup)
    else:
        reuse(stage, work, frames, target, "event")


if __name__ == "__main__":
    trial(sys.argv[1], *map(Path, sys.argv[2:]))
