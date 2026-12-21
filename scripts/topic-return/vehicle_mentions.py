"""Propose earlier accounts blind to the route key. Check against whole histories."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from action_windows_tracks import worlds
from clauses import csv_rows
from discover import graph
from identity_slots_dates import verify
from measure import save, sha
from witness import conflicts, domains, inputs, mask, vector

from recurrence import Index, inspect


def propose(notes, prior, out):
    folder = out / "sightings"
    folder.mkdir()
    (folder / "probe").symlink_to(prior / "base/graph/probe")
    seen = {}
    rows = []
    all_reports = csv_rows(notes / "temporal-agreement/reports.csv")
    assert (
        len(all_reports) == 20
        and sum(16 + len(r["text"]) for r in all_reports) <= 16000
    )
    # Origins inferred earlier from masked messages. Keep only distinct accounts.
    accepted = {
        r["source"]
        for r in csv_rows(notes / "source-traces/filter.csv")
        if not r["parent"]
    }
    with graph(folder) as execute:
        for r in all_reports:
            key = r["id"]
            if key not in accepted:
                continue
            text = r["text"]
            cut = int(r["received"])
            assert all(t[0] < cut for t in seen.values())
            seen[key] = (cut, "", text, "")
            keys = list(seen)
            index = Index([(t[2], "") for t in seen.values()])
            a = np.asarray([vector(t[2]) for t in seen.values()])
            order = range(len(keys))
            _, _, topic, n = index.search(text, a @ a[-1], len(keys))
            edges = [p for p in index.previous(order, topic) if p[0] == len(keys) - 1]
            flat, joint, paths = inspect(
                execute, seen, keys, a, text, a[-1], order, edges
            )
            if joint:
                assert joint[0] == key and [key, joint[1]] in paths
            rows.append(
                {
                    "id": key,
                    "earlier": len(keys) - 1,
                    "links": len(paths),
                    "extra": n,
                    "flat": next((k for k in flat if k != key), ""),
                    "guided": joint[1] if joint else "",
                }
            )
    assert len(rows) == 18
    save(out / "sightings.csv", rows)
    save(
        out / "sighting-seal.csv",
        [{"file": "sightings.csv", "sha256": sha(out / "sightings.csv")}],
    )


def score(s, notes, prior, out):
    verify(notes, out, "sighting-seal.csv", "topic-return")
    items, spec, roads, texts = inputs(notes, s / "repeated-events-v1/windows")
    for i, r in items.items():
        r["pattern"] = mask(r["pattern"], texts[i]["text"])
    bad = conflicts(
        items, roads, prior / "reports/vehiclesRun/vehicles/native", out / "sightings"
    )
    key = {v["id"]: i for i, v in items.items()}
    guesses = csv_rows(out / "sightings.csv")
    assert {r["id"] for r in guesses} == key.keys()
    history = {}
    for cut in sorted(
        {r["received"] for r in items.values()}
        | {
            a[-1]
            for a in spec["anchors"]
            if a[-1] > max(r["received"] for r in items.values())
        }
    ):
        history[cut] = list(worlds(domains(items, spec["anchors"], roads, cut), bad, 0))
        assert history[cut]
    truth = {
        r["id"]: r["entity"]
        for r in csv_rows(notes / "temporal-agreement/routes-key.csv")
    }
    groups = defaultdict(Counter)
    end = max(r["received"] for r in items.values())
    for row in guesses:
        i = key[row["id"]]
        stage_map = {
            "arrival": items[i]["received"],
            "final": end,
            **{f"later{c}": c for c in history if c > end},
        }
        for stage, cut in stage_map.items():
            for arm in ("flat", "guided"):
                data = groups[stage, arm]
                data["cases"] += 1
                if not row[arm]:
                    data["absent"] += 1
                    continue
                j = key[row[arm]]
                agree = {w[i][0] == w[j][0] for w in history[cut]}
                verdict = (
                    "fixed"
                    if agree == {True}
                    else "impossible"
                    if agree == {False}
                    else "mixed"
                )
                status = "same" if truth[row["id"]] == truth[row[arm]] else "different"
                data[status] += 1
                data[verdict + "_" + status] += 1
    fields = (
        "cases",
        "absent",
        "same",
        "different",
        "fixed_same",
        "fixed_different",
        "mixed_same",
        "mixed_different",
        "impossible_same",
        "impossible_different",
    )
    save(
        out / "associations.csv",
        [
            {"stage": k, "method": m, **{x: c[x] for x in fields}}
            for (k, m), c in groups.items()
        ],
    )


if __name__ == "__main__":
    s, notes, prior, out = map(Path, sys.argv[2:])
    if sys.argv[1] == "propose":
        propose(notes, prior, out)
    else:
        score(s, notes, prior, out)
