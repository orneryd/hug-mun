"""Keep association recall and report promotion independently switchable."""

import sys
from pathlib import Path

import resolve_read
from clauses import tokens
from context_read import capped
from entity_read import expansions
from reader import digest, load
from relation_audit import score

ARMS = ("layered", "verified_expansion", "priority")


def inputs(key, root, work, *args):
    old = resolve_read.inputs(key, root, (work / "previous").resolve(), *args)
    snapshot = load(work / "verified" / (key + ".json"))
    return old, frozenset(snapshot)


def policies(broad, base, confirmed, overlap):
    # Stable partitions preserve the old rank inside each tier.
    keep = set(base) | confirmed
    return {
        "layered": sorted(broad, key=lambda k: (-overlap(k), k not in confirmed)),
        "verified_expansion": [k for k in broad if k in keep],
        "priority": sorted(broad, key=lambda k: k not in confirmed),
    }


def retrieve(data, hits, question):
    previous, snapshot = data
    paths, arms = resolve_read.retrieve(previous, hits, question)
    direct, broad = arms["Hybrid_mentions"]
    base = arms["isolated_combined"][1]
    row = previous[0][1][digest([question, hits])]
    candidates = expansions(row, "Hybrid")["mentions"] - set(direct)
    assert set(broad) == set(base) | candidates
    selected = candidates & snapshot
    words = tokens(question)

    def overlap(k):
        return len(words & tokens(paths[k]["Quote"]))

    assert broad == sorted(broad, key=lambda k: -overlap(k))
    for arm, group in policies(broad, base, selected, overlap).items():
        arms[arm] = direct, group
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
            trials=[(arm, "Hybrid_mentions") for arm in ARMS],
            paired=[("layered", "same_mentions"), ("layered", "verified_expansion")],
            load_graph=inputs,
            select_arms=retrieve,
        )
