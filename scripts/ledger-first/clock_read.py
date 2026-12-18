"""One-hop retrieval on the final as-reported snapshot, with fixed evidence budgets."""

import sys
from pathlib import Path

import relation_read
from context_read import capped
from dual_read import choose
from reader import load
from relation_audit import score

KINDS = ("local", "wide")
ARMS = ("report", "day", "revision", "combined")


def inputs(key, root, work, dual, chain, alias, prior, frames, oc):
    old = relation_read.inputs(
        key, root, (work / "previous").resolve(), dual, chain, alias, prior, frames, oc
    )
    graph = load(work / "graphs" / (key + ".json"))
    return old, graph


def neighbors(edges, seeds, spans):
    extra = {k: set() for k in ARMS}
    for kind, a, b in [*edges["arcs"], *(("REPORT", x, y) for x, y in edges["report"])]:
        if (a in seeds) == (b in seeds) or spans[a]["Turn"] == spans[b]["Turn"]:
            continue
        dest = b if a in seeds else a
        label = {"PRECEDES": "day", "SUPERSEDES": "revision", "REPORT": "report"}[kind]
        extra[label].add(dest)
        if label != "report":
            extra["combined"].add(dest)
    return extra


def retrieve(data, hits, question, *, kinds=KINDS):
    old, graph = data
    history = old[0]
    spans = history[2]
    paths, arms = relation_read.retrieve(old, hits, question)
    direct, prior = arms["together_history"]

    def follow(_, p, rank):
        p.update(paths)
        for group in kinds:
            for arm, extra in neighbors(graph[group], set(direct), spans).items():
                for k in extra:
                    p.setdefault(k, spans[k])
                    paths.setdefault(k, spans[k])
                arms[group + "_" + arm] = (direct, sorted(set(prior) | extra, key=rank))

    choose(history[0]["linked"], hits, question, follow)
    return paths, arms


if __name__ == "__main__":
    args = list(map(Path, sys.argv[2:]))
    if sys.argv[1] == "prepare":
        capped(*args, load_graph=inputs, select_arms=retrieve)
    else:
        trials = [(g + "_" + a, "together_history") for g in KINDS for a in ARMS]
        paired = [(g + "_day", g + "_report") for g in KINDS]
        score(
            sys.argv[1],
            *args,
            controls=args[0] / "previous",
            trials=trials,
            paired=paired,
            load_graph=inputs,
            select_arms=retrieve,
        )
