"""Compare the new views with every prior arm under identical budgets."""

import sys
from pathlib import Path

import clock_read
from clock_reach import reach
from context_read import capped
from reader import load
from relation_audit import score
from role_graph import ARMS


def inputs(key, root, work, *args):
    old, previous = clock_read.inputs(key, root, (work / "previous").resolve(), *args)
    current = load(work / "graphs" / (key + ".json"))
    assert set(current) == set(ARMS)
    return old, previous | current


def retrieve(data, hits, question):
    return clock_read.retrieve(data, hits, question, kinds=(*clock_read.KINDS, *ARMS))


if __name__ == "__main__":
    mode = sys.argv[1]
    args = list(map(Path, sys.argv[2:]))
    if mode == "prepare":
        capped(*args, load_graph=inputs, select_arms=retrieve)
    else:
        assert mode in ("coverage", "capped")
        trials = [(g + "_" + a, "wide_day") for g in ARMS for a in clock_read.ARMS]
        pairs = [(g + "_combined", "local_day") for g in ARMS]
        pairs.extend(
            [
                ("isolated_combined", "checked_combined"),
                ("single_occ_combined", "occ_combined"),
                ("single_typed_combined", "typed_combined"),
                ("checked_combined", "typed_combined"),
                ("typed_combined", "occ_combined"),
            ]
        )
        score(
            mode,
            *args,
            controls=args[0] / "previous",
            trials=trials,
            paired=pairs,
            load_graph=inputs,
            select_arms=retrieve,
        )
        if mode == "coverage":
            reach(args[0], args[1], args[-1], kinds=ARMS)
