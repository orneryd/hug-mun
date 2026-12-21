"""Materialize views before seeing either synthetic key or benchmark annotations."""

import json
import sys
from itertools import combinations
from pathlib import Path

from action_windows_tracks import compare, domains, inputs, worlds
from possible import NOTES, freeze

from ledger import at, domain, example


def build(s, out):
    items, rounds = freeze(s)
    _, spec, roads, _ = inputs(NOTES, s / "repeated-events-v1/windows")
    bad = {
        (i, j, t, u)
        for i, j in combinations(items, 2)
        for t in range(items[i]["lo"], items[i]["hi"] + 1)
        for u in range(items[j]["lo"], items[j]["hi"] + 1)
        if abs(t - u) < roads[items[i]["place"], items[j]["place"]]
    }
    series = {}
    receipts = {}

    def add(slot, t, row):
        versions = series.setdefault(slot, [])
        if not versions or versions[-1]["payload"] != row:
            if versions:
                versions[-1]["until"] = t
            versions.append({"since": t, "until": None, "payload": row})

    for stage, cut, claims, pairs in rounds:
        if stage == "final":
            continue
        h = list(worlds(domains(items, spec["anchors"], roads, cut), bad, 0))
        for i, (ids, times, _, _) in claims.items():
            key = items[i]["id"]
            receipts[key] = items[i]["received"]
            joint = {(w[i][0], w[i][1]) for w in h}
            assert {v for v, t in joint} == ids and {t for v, t in joint} == times
            add(
                key,
                cut,
                {
                    "actor": domain(ids),
                    "minute": domain(times),
                    "joint": domain(joint),
                    "place": items[i]["place"],
                    "source": key,
                },
            )
        for (i, j), signs in pairs.items():
            key = items[i]["id"] + "/" + items[j]["id"]
            receipts[key] = max(items[i]["received"], items[j]["received"])
            assert signs == {compare(w[i][1], w[j][1]) for w in h}
            add(key, cut, {"order": domain(signs), "source": key})
    history = example()
    for t in range(1, 22):
        add(history[0].slot, t, at(history, history[0].slot, t, 5))
    assert len(series) == 172
    (out / "domains.json").write_text(
        json.dumps({"receipts": receipts, "series": series}, sort_keys=True)
    )


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
