"""Follow the verified entity paths on top of unchanged, direct evidence."""

import sys
from pathlib import Path

import role_read
from context_read import capped
from dual_read import choose
from entity_check import CHANNELS
from reader import digest, load
from relation_audit import score

VARIANTS = ("latest", "timeline", "recent", "mentions", "union")


def inputs(key, root, work, *args):
    prior = role_read.inputs(key, root, (work / "previous").resolve(), *args)
    rankings = load(work / "verified" / (key + ".json"))
    queries = load(root / "questions" / (key + ".json"))
    control = load(root / "runs" / key / "result.json")
    table = {}
    for q, raw, row in zip(queries, control, rankings, strict=True):
        sig = digest([q, raw["96"]])
        assert table.setdefault(sig, row) == row
    return prior, table


def expansions(row, channel):
    extra = {v: set() for v in VARIANTS}
    for topic in row[channel]:
        for field, path in row["paths"][topic].items():
            head, trail = (
                ("recent", "mentions") if field == "report" else ("latest", "timeline")
            )
            extra[head].add(path[0])
            extra[trail].update(path)
            extra["union"].update(path)
    return extra


def retrieve(data, hits, question):
    prior, table = data
    row = table[digest([question, hits])]
    paths, arms = role_read.retrieve(prior, hits, question)
    history = prior[0][0]
    spans = history[2]
    direct, prev = arms["isolated_combined"]

    def follow(_, positions, rank):
        positions.update(paths)
        for channel in CHANNELS:
            for kind, extra in expansions(row, channel).items():
                extra.difference_update(direct)
                for k in extra:
                    paths.setdefault(k, spans[k])
                    positions.setdefault(k, spans[k])
                arms[channel + "_" + kind] = direct, sorted(set(prev) | extra, key=rank)

    choose(history[0]["linked"], hits, question, follow)
    return paths, arms


if __name__ == "__main__":
    mode = sys.argv[1]
    args = list(map(Path, sys.argv[2:]))
    if mode == "prepare":
        capped(*args, load_graph=inputs, select_arms=retrieve)
    else:
        assert mode in ("coverage", "capped")
        trials = [
            (c + "_" + a, "isolated_combined") for c in CHANNELS for a in VARIANTS
        ]
        pairs = [
            ("Hybrid_timeline", "Hybrid_latest"),
            ("Hybrid_mentions", "Hybrid_recent"),
            ("Hybrid_union", "Hybrid_mentions"),
            ("Hybrid_union", "Hybrid_timeline"),
        ]
        pairs.extend(
            ("Hybrid_" + a, c + "_" + a)
            for a in ("timeline", "mentions", "union")
            for c in ("Lexical", "Dense")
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
