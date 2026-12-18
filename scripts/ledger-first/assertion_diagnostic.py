"""Post hoc structural controls only. Never supply the results to a reader."""

import re
import sys
from collections import Counter
from itertools import pairwise
from pathlib import Path

from assertion_ledger import AFTER, DURATION
from assertion_trial import read_index
from assertion_walk import evaluate, given, link, trial
from clauses import csv_rows
from measure import save, sha
from neighbor_trial import proof
from reader import digest, load

CUES = re.compile(
    r"\b(lasted|following day|next day|days? later|weeks? later|days? after|weeks? after|for two weeks)\b",
    re.IGNORECASE,
)


def exercise(sequence):
    nodes = {x["key"]: x for x in sequence}
    edges = [link(a, b) for a, b in pairwise(sequence)]
    a, b = sequence[0], sequence[-1]
    span = b["ordinal"] - a["ordinal"]
    case = trial(given(a), given(b), nodes) | {"path": edges}
    broken = case | {"path": edges[: len(edges) // 2] + edges[len(edges) // 2 + 1 :]}
    backward = trial(given(b), given(a), nodes) | {
        "path": [link(x, y) for x, y in pairwise(sequence[::-1])]
    }
    assert (
        evaluate(case) == span
        and evaluate(broken) is None
        and evaluate(backward) is None
    )
    return [case, broken, backward]


def run(lab, f, store, notes):
    records = []
    cases = []
    cues = Counter()
    attachments = []
    chains = []
    for row in csv_rows(lab / "inventory.csv"):
        scope = row["scope"]
        source = f / "inputs" / (scope + ".json")
        cells = store / "store" / source.name
        assert sha(source) == row["input"] and sha(cells) == row["cells"]
        raw = dict(load(source))
        for text in raw.values():
            cues.update(m[1].lower() for m in CUES.finditer(text))
        for r in load(cells):
            q = raw[r["turn"]][r["lo"] : r["hi"]]
            cues["assertion_duration"] += bool(DURATION.fullmatch(q))
            cues["assertion_offset"] += bool(AFTER.search(q))
        index = read_index(lab, row)
        days = {}
        for t, group in sorted(index.items()):
            for x in group:
                if x["method"] == "neighbor":
                    attachments.append(
                        {
                            "scope": scope,
                            "turn": t,
                            "key": x["key"],
                            "direction": "preceding"
                            if x["sources"][0][0] != x["key"]
                            else "following",
                            "full": int(bool(x["ordinal"])),
                        }
                    )
                if x["ordinal"]:
                    days.setdefault(x["ordinal"], x)
        seq = [days[d] for d in sorted(days)]
        days_apart = ""
        if len(seq) > 1:
            controls = exercise(seq)
            cases.extend(controls)
            days_apart = evaluate(controls[0])
            for i, (a, b) in enumerate(pairwise(seq)):
                chains.append(
                    {
                        "scope": scope,
                        "step": i + 1,
                        "src": a["key"],
                        "dst": b["key"],
                        "days": b["ordinal"] - a["ordinal"],
                        "report_reversed": int(a["turn"] > b["turn"]),
                        "shared_turn": int(a["turn"] == b["turn"]),
                    }
                )
        records.append(
            {
                "scope": scope,
                "days": len(days),
                "steps": max(0, len(days) - 1),
                "span": days_apart,
                "trace": digest([x["key"] for x in seq]),
            }
        )
    assert cases and proof("AssertionWalk", cases) == [evaluate(t) for t in cases]
    save(notes / "timeline.csv", records)
    save(notes / "links.csv", chains)
    save(notes / "attachments.csv", attachments)
    save(notes / "cues.csv", [{"cue": k, "count": v} for k, v in sorted(cues.items())])
    print(
        "walks",
        len(cases) // 3,
        "steps",
        len(chains),
        "reversed",
        sum(x["report_reversed"] for x in chains),
        "same",
        sum(x["shared_turn"] for x in chains),
        "longest",
        max(r["steps"] for r in records),
    )
    print(cues)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
