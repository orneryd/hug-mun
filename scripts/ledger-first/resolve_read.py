"""Matched identity comparison with fixed direct positions and candidate ranks."""

import sys
from pathlib import Path

import entity_read
from context_read import capped
from dual_read import choose
from reader import load
from relation_audit import score

KINDS = ("timeline", "mentions", "union")
MODES = ("same", "witness")


def inputs(key, root, work, *args):
    base = entity_read.inputs(key, root, (work / "previous").resolve(), *args)
    variants = load(work / "verified" / (key + ".json"))
    return base, {
        mode: dict(zip(base[1], variants[mode], strict=True)) for mode in MODES
    }


def retrieve(data, hits, question):
    base, variants = data
    paths, arms = entity_read.retrieve(base, hits, question)
    history = base[0][0][0]
    direct, neighbors = arms["isolated_combined"]
    sig = entity_read.digest([question, hits])

    def follow(_, p, rank):
        p.update(paths)
        for mode in MODES:
            groups = entity_read.expansions(variants[mode][sig], "Hybrid")
            for kind in KINDS:
                keep = groups[kind] - set(direct)
                assert keep.issubset(paths)
                arms[mode + "_" + kind] = (
                    direct,
                    sorted(set(neighbors) | keep, key=rank),
                )

    choose(history[0]["linked"], hits, question, follow)
    return paths, arms


if __name__ == "__main__":
    mode = sys.argv[1]
    args = list(map(Path, sys.argv[2:]))
    if mode == "prepare":
        capped(*args, load_graph=inputs, select_arms=retrieve)
    else:
        assert mode in ("coverage", "capped")
        trials = [(m + "_" + a, "Hybrid_" + a) for m in MODES for a in KINDS]
        score(
            mode,
            *args,
            controls=args[0] / "previous",
            trials=trials,
            paired=[("witness_mentions", "same_mentions")],
            load_graph=inputs,
            select_arms=retrieve,
        )
