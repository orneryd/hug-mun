"""Matched one-hop retrieval and priority ablations with frozen direct hits."""

import sys
from pathlib import Path

import promotion_read
from clauses import tokens
from context_read import capped
from entity_read import expansions
from reader import digest, load
from relation_audit import score

ARMS = (
    "meaning",
    "identity_link",
    "semantic_joint",
    "unfiltered",
    "unfiltered_meaning",
)
PAIRED = [("semantic_joint", arm) for arm in ARMS if arm != "semantic_joint"]


def inputs(key, root, work, *args):
    previous = promotion_read.inputs(key, root, (work / "previous").resolve(), *args)
    graph = load(work / "graphs" / (key + ".json"))
    return previous, graph


def adjacent(edges, seeds):
    return {b if a in seeds else a for a, b in edges if (a in seeds) != (b in seeds)}


def policies(graph, seeds, direct, broad, overlap):
    existing = set(direct) | set(broad)
    roles = graph["roles"]

    def expand(name):
        new = adjacent(graph[name], seeds) - existing
        ordered = broad + sorted(
            new, key=lambda pos: tuple(map(int, pos[1:].split(".")))
        )
        return sorted(ordered, key=lambda pos: -overlap(pos))

    def prioritize(order):
        return sorted(order, key=lambda pos: (-overlap(pos), roles.get(pos) != "E"))

    linked = expand("linked")
    unfiltered = expand("proposals")
    return {
        "meaning": prioritize(broad),
        "identity_link": linked,
        "semantic_joint": prioritize(linked),
        "unfiltered": unfiltered,
        "unfiltered_meaning": prioritize(unfiltered),
    }


def retrieve(data, hits, question):
    previous, graph = data
    paths, arms = promotion_read.retrieve(previous, hits, question)
    direct, broad = arms["layered"]
    # Same occurrence store used by entity_read.retrieve for hybrid mentions.
    entity = previous[0][0]
    spans = entity[0][0][0][2]
    lookup = entity[1][digest([question, hits])]
    seeds = set(direct) | expansions(lookup, "Hybrid")["mentions"]
    words = tokens(question)

    def overlap(k):
        if k not in paths:
            paths[k] = spans[k]
        return len(words & tokens(paths[k]["Quote"]))

    orders = policies(graph, seeds, direct, broad, overlap)
    for name, group in orders.items():
        assert (
            not set(group) & set(direct)
            and set(broad) <= set(group)
            and len(group) == len(set(group))
        )
        for k in group:
            if k in graph["quotes"]:
                assert digest(paths[k]["Quote"]) == graph["quotes"][k]
        arms[name] = direct, group
    return paths, arms


if __name__ == "__main__":
    mode = sys.argv[1]
    args = list(map(Path, sys.argv[2:]))
    if mode == "prepare":
        capped(*args, load_graph=inputs, select_arms=retrieve)
    else:
        assert mode in ("coverage", "capped")
        score(
            mode,
            *args,
            controls=args[0] / "previous",
            trials=[(arm, "layered") for arm in ARMS],
            paired=PAIRED,
            load_graph=inputs,
            select_arms=retrieve,
        )
