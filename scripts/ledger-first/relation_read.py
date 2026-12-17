"""Change only the permitted one-hop edge set. Read no answer labels."""

import sys
from pathlib import Path

from context_read import capped, graph_inputs, select
from dual_read import choose
from reader import load
from relation_graph import CAUSE, CO, DIRECTED, RESULT

VARIANTS = (
    CO,
    *DIRECTED,
    "claims",
    "confirmed",
    "together",
    "extended_claims",
    "extended",
)


def inputs(key, root, work, dual, chain, alias, prior, frames, oc):
    history = graph_inputs(
        key, root, (work / "previous").resolve(), dual, chain, alias, prior, frames, oc
    )
    store = work / "db" / "stores" / key
    graph = load(store / "paths.json")
    proposals = load(store / "links.json")
    for e in proposals:
        x, y = e["left"], e["right"]
        assert graph[x]["Next"] == y and graph[y]["Previous"] == x
        assert graph[x].get("To", "") == e["types"] == graph[y].get("From", "")
    return history, graph, proposals


def variants(e, kinds):
    if not kinds:
        return set()
    directed = kinds - {CO}
    active = set()
    if directed:
        active.update(("extended_claims", "extended"))
    if e["matched"]:
        active.update(kinds)
        active.update(("together", "extended"))
        if directed:
            active.add("claims")
        if (CAUSE in kinds and e["vote"] == "C") or (
            RESULT in kinds and e["vote"] == e["results"]
        ):
            active.add("confirmed")
    return active


def retrieve(data, hits, question):
    history, graph, proposals = data
    earlier, arms = select(history, hits, question)
    direct = arms["dual"][0]
    seeds = set(direct)
    add = {k: set() for k in VARIANTS}
    for e in proposals:
        x, y = e["left"], e["right"]
        if (x in seeds) == (y in seeds):
            continue
        peer = y if x in seeds else x
        kinds = set(graph[x].get("To", "").split("|")) - {""}
        for arm in variants(e, kinds):
            add[arm].add(peer)

    def follow(_, paths, rank):
        for k in arms["history"][1]:
            paths.setdefault(k, earlier[k])
        for k in set.union(*add.values()):
            if k in paths:
                assert all(
                    paths[k][f] == graph[k][f]
                    for f in ("Quote", "Turn", "Offset", "Next")
                )
            paths[k] = graph[k]
        for arm, extra in add.items():
            for suffix, ref in (("", "dual"), ("_history", "history")):
                arms[arm + suffix] = direct, sorted(set(arms[ref][1]) | extra, key=rank)
        assert arms[CO] == arms["near"] == arms["together"]

    paths, _ = choose(history[0]["linked"], hits, question, follow)
    return paths, arms


if __name__ == "__main__":
    capped(*map(Path, sys.argv[1:]), load_graph=inputs, select_arms=retrieve)
