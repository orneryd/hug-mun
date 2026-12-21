"""After sealing, score single passages and source-bounded windows identically across methods."""

import sys
from collections import Counter, defaultdict
from itertools import pairwise
from pathlib import Path

from clauses import csv_rows
from clock_audit import direction, witnesses
from identity_slots_dates import verify
from intact_score import paired
from inventory_score import records
from measure import save
from reader import load
from repeat import unpack
from sequence_score import ordered

from episodes import ARMS


def windows(bank, view):
    result = {}
    for k, rows in view.items():
        pos = {row[0]: i for i, row in enumerate(bank[k])}
        assert len(pos) == len(bank[k])
        extended = list(rows)
        for (a, b, t), (x, y, u) in pairwise(rows):
            if (
                a in pos
                and x in pos
                and pos[x] == pos[a] + 1
                and b == bank[k][pos[a]][1]
                and 0 <= x - b <= 16
            ):
                extended.append((a, y, t + " " + u))
        result[k] = extended
    return result


def run(s, notes, out):
    verify(notes, out, "seal.csv", "episode-context")
    measures = defaultdict(dict)
    flags = defaultdict(Counter)
    arms = ("prior", *ARMS)
    for name, cat, width, _, _, bank, _, groups, ref in records(
        s, s / "event-spans-v1", s / "selective-open-v1/trial"
    ):
        if width != 192 or cat != "event_ordering":
            continue
        pages = load(out / "pack" / (name.rsplit("-", 1)[0] + ".json"))[name]
        cited = {opt[0] for g in groups for opt in g if len(opt) == 1}
        for m in arms:
            view = unpack(bank, pages[m])[2]
            view = {k: view[k] for k in view if k in cited}
            for kind, data in [("single", view), ("window", windows(bank, view))]:
                choices = list(witnesses(data, ref, False))
                value = ordered(choices)
                measures[m, kind][name] = (value, len(ref))
                flags[m, kind].update(direction(a, b) for a, b in pairwise(choices))
    summary = []
    pairs = []
    checks = {
        r["method"]: int(r["chronological"])
        for r in csv_rows(out / "ordering-summary.csv")
    }
    for (m, kind), results in measures.items():
        n = sum(b for a, b in results.values())
        matched = sum(a for a, b in results.values())
        assert (
            len(results) == 200 and n == 1536 and sum(flags[m, kind].values()) == 1336
        )
        if kind == "single":
            assert matched == checks[m]
        summary.append(
            {
                "method": m,
                "mode": kind,
                "matched": matched,
                "total": n,
                "complete": sum(a == b for a, b in results.values()),
                **{
                    k: flags[m, kind][k]
                    for k in ("forward", "both", "reverse", "shared", "missing")
                },
            }
        )
        if kind == "window":
            for cmp in ["prior", "guided", "Pair"]:
                if m == cmp:
                    continue
                diffs = {
                    k: (measures[cmp, kind][k][0], a) for k, (a, b) in results.items()
                }
                pairs.append({"control": cmp, "method": m, **paired(diffs)})
    save(out / "windows.csv", summary)
    save(out / "window-deltas.csv", pairs)
    rows = csv_rows(out / "paths.csv")
    save(
        out / "routes.csv",
        [
            {
                "all": len(rows),
                "proposals": sum(int(r["links"]) for r in rows),
                "nonempty": sum(int(r["links"]) > 0 for r in rows),
                "guided": sum(int(r["live"]) for r in rows),
                "reranked": sum(int(r["different"]) for r in rows),
                "local_offers": sum(int(r["neighbors"]) > 0 for r in rows),
                "local_used": sum(int(r["Pair_local"]) > 0 for r in rows),
                "linked_used": sum(int(r["Pair_linked"]) > 0 for r in rows),
            }
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
