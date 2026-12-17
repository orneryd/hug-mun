"""Fixed search, one-hop expansion, two timelines. No reference labels."""

import sys
from pathlib import Path

from chain_cross import cross_groups
from chain_read import candidates, ranker
from frame_reader import prepare_pairs, reuse
from frame_results import score_pairs
from occurrence_read import candidates as previous
from occurrence_read import sources
from provisional_read import permitted
from reader import load

ARMS = ("dual", "near", "rule", "linked")


def inputs(scope, work, chain, alias, prior, frames, oc):
    folder = work / "db" / "stores" / scope
    base, extra, signals = sources(scope, oc, chain, alias, prior, frames)
    graph = load(folder / "paths.json")
    pairs = load(folder / "links.json")
    for k in graph.keys() & extra["occur"].keys():
        p = graph[k]
        old = extra["occur"][k]
        assert all(
            p[f] == old[f] for f in ("Turn", "Offset", "Quote", "Next", "Previous")
        )
        assert (p.get("OccurredBefore", ""), p.get("OccurredAfter", "")) == (
            old["Earlier"],
            old["Later"],
        )
    # Use the new store's occurrence edges for the earlier arm as well.
    extra["occur"] = extra["occur"] | {
        k: {
            **row,
            "Earlier": row.get("OccurredBefore", ""),
            "Later": row.get("OccurredAfter", ""),
        }
        for k, row in graph.items()
    }
    return base, extra, signals, graph, pairs


def choose(data, hits, question, follow=None):
    base, extra, signals, graph, pairs = data
    paths, arms = previous(base, extra, signals, hits, question)
    direct, neighbors = arms["full"]
    _, talk = cross_groups(graph, candidates(graph, hits, question))
    common = set(neighbors) | (set(talk) & permitted(graph, direct, base[-1]))
    additions = {arm: set() for arm in ARMS}
    for p in pairs:
        x, y = p["left"], p["right"]
        if p["apart"] or ((x in direct) == (y in direct)):
            continue
        assert graph[x]["Next"] == y and graph[y]["Previous"] == x
        dest = y if x in direct else x
        additions["near"].add(dest)
        if p["rule"] != "N":
            additions["rule"].add(dest)
        if graph[x].get("To"):
            assert graph[x]["To"] == graph[y]["From"] and p["linked"] != "N"
            additions["linked"].add(dest)
    priority = ranker(paths, question)

    def rank(k):
        overlap, *rest = priority(k)
        outcome, impact = signals.get(k, ("unknown", "unknown"))
        return (overlap, outcome == "unknown", impact == "unknown", *rest)

    for arm in ARMS:
        arms[arm] = direct, sorted(common | additions[arm], key=rank)
    if follow:
        follow(arms, paths, rank)
    return paths, arms


def trial(stage, work, chain, alias, prior, frames, oc, target):
    def get(scope):
        return inputs(scope, work, chain, alias, prior, frames, oc)

    def select(scope, hits, text):
        return choose(get(scope), hits, text)

    def lookup(scope):
        (lit, prev, latest, _), extra, _, _graph, _ = get(scope)
        return extra["occur"] | extra["event"] | latest | prev | lit

    # Pair 1 repeats the last study. Pair 2 isolates just cross-clause inference.
    if stage == "prepare":
        for arm, control, orig in (
            ("dual", "full", oc),
            ("linked", "dual", work / "dual"),
        ):
            (work / arm).mkdir(exist_ok=True)
            prepare_pairs(work / arm, orig, target, (control, arm), select)
    elif stage == "results":
        study = "occurrence"
        for arm, control in (("dual", "full"), ("linked", "dual")):
            folder = target / arm
            folder.mkdir(exist_ok=True)
            score_pairs(work / arm, folder, study, control, arm, lookup)
            study = folder.resolve()
    else:
        reuse(stage, work / "dual", oc, target, "full")
        reuse(stage, work / "linked", work / "dual", target, "dual")


if __name__ == "__main__":
    trial(sys.argv[1], *map(Path, sys.argv[2:]))
