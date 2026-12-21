"""Replay a fixed disagreement rule using blind choices. No fitting or new calls."""

import csv
import json
import sys
from pathlib import Path

from attach_score import compatible, reference
from measure import save
from resolve_audit import labels


def read(p):
    with p.open() as f:
        return {r["key"]: r for r in csv.DictReader(f)}


def run(s, old, notes, out):
    panel = {r["key"]: r for r in json.loads((old / "panel.json").read_text())}
    prev = read(notes / "weight-bridge/choices.csv")
    primary = {k: int(r["ungated"]) for k, r in prev.items()}
    other = {k: int(r["native"]) for k, r in prev.items()}
    route = {k for k in primary if primary[k] != other[k]}
    selections = {"direct": (primary, set())}
    live = {k for k, r in panel.items() if r["ids"]}
    assert len(live) == 363 and route <= live
    for arm in ["metal", "qwen"]:
        model = {
            k: int(v["linear"]) for k, v in read(out / (arm + "-decisions.csv")).items()
        }
        assert set(model) == set(primary) == set(panel)
        selections[arm] = (model, live)
        selections[arm + "-disagreement"] = (
            {k: model[k] if k in route else v for k, v in primary.items()},
            route,
        )
    for picks, _ in selections.values():
        assert all(v in panel[k]["ids"] + [0] for k, v in picks.items())
    result = []
    for version in ["original", "corrected"]:
        g = {}
        for n, q, _, groups in labels(s / "beam-full-2026-12-17"):
            if not groups:
                continue
            if version == "corrected":
                scope, j = n.rsplit("-", 1)
                q = json.loads(
                    (
                        s / "event-spans-v1/corrected" / scope / "rubrics.json"
                    ).read_text()
                )["temporal_reasoning"][int(j) - 1]
            for suffix, group, day in zip("ab", groups, reference(q), strict=True):
                k = n + suffix
                r = panel[k]
                g[k] = {
                    i
                    for i, (t, *d) in zip(r["ids"], r["meta"], strict=True)
                    if t in group and compatible(d, day)
                }
        assert len(g) == 390
        for method, (picks, calls) in selections.items():
            hits = [picks[k] in v for k, v in g.items()]
            result.append(
                {
                    "panel": version,
                    "method": method,
                    "n": len(g),
                    "hits": sum(hits),
                    "pairs": sum(
                        a and b for a, b in zip(hits[::2], hits[1::2], strict=True)
                    ),
                    "calls": len(calls & g.keys()),
                    "abstained": sum(not picks[k] for k in g),
                }
            )
    movements = {"r01": 1, "r05": 2, "r08": 3, "r10": 3}
    fiction = {k for k in panel if k.startswith("r")}
    for cut in ["arrival", "final"]:
        for method, (picks, calls) in selections.items():
            result.append(
                {
                    "panel": cut,
                    "method": method,
                    "n": len(fiction),
                    "hits": sum(picks[k] == v for k, v in movements.items()),
                    "pairs": "",
                    "calls": len(calls & fiction),
                    "abstained": sum(not picks[k] for k in fiction),
                }
            )
    save(out / "route.csv", result)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
