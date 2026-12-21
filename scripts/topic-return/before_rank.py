"""Compare eligibility before ranking with checking the top suggestion afterwards."""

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


def supported(options, mode):
    if not options:
        raise ValueError("no feasible history")
    if mode == "some":
        return True in options
    if mode == "every":
        return options == {True}
    raise ValueError(mode)


def build(s, notes, prior, out):
    verify(notes, out, "sighting-seal.csv", "topic-return")
    items, spec, roads, texts = inputs(notes, s / "repeated-events-v1/windows")
    for i, r in items.items():
        r["pattern"] = mask(r["pattern"], texts[i]["text"])
    folder = out / "selection"
    folder.mkdir()
    (folder / "probe").symlink_to(prior / "base/graph/probe")
    bad = conflicts(items, roads, prior / "reports/vehiclesRun/vehicles/native", folder)
    mapping = {r["id"]: i for i, r in items.items()}
    end = max(r["received"] for r in items.values())
    later = {a[-1] for a in spec["anchors"] if a[-1] > end}
    histories = {
        cut: list(worlds(domains(items, spec["anchors"], roads, cut), bad, 0))
        for cut in sorted(later | {v["received"] for v in items.values()})
    }
    docs = {}
    rows = []
    with graph(folder) as execute:
        for row in csv_rows(out / "sightings.csv"):
            name = row["id"]
            i = mapping[name]
            q = texts[i]["text"]
            seen = items[i]["received"]
            docs[name] = (seen, "", q, "")
            keys = list(docs)
            assert all(items[mapping[r]]["received"] < seen for r in keys[:-1])
            a = np.array([vector(r[2]) for r in docs.values()])
            index = Index([(t[2], "") for t in docs.values()])
            order = range(len(keys))
            _, _, topic, _ = index.search(q, a @ a[-1], len(keys))
            neighbors = [
                j for k, j in index.previous(order, topic) if k == len(keys) - 1
            ]
            assert len(neighbors) == int(row["links"])
            for stage, cut in [("arrival", seen), ("final", end)] + [
                (f"later{t}", t) for t in sorted(later)
            ]:
                same = {
                    k: {w[i][0] == w[mapping[k]][0] for w in histories[cut]}
                    for k in keys[:-1]
                }
                for test in ("some", "every"):
                    allowed = {k for k, v in same.items() if supported(v, test)}
                    for method in ("post", "topic", "all"):
                        eligible = [
                            j
                            for j in (
                                neighbors if method == "topic" else range(len(keys) - 1)
                            )
                            if keys[j] in allowed
                        ]
                        if method == "post":
                            choice = row["guided"] if row["guided"] in allowed else ""
                            eligible = [keys.index(choice)] if choice else []
                        else:
                            edges = [(len(keys) - 1, j) for j in eligible]
                            _, joint, _ = inspect(
                                execute, docs, keys, a, q, a[-1], order, edges
                            )
                            choice = joint[1] if joint else ""
                            assert not choice or (
                                joint[0] == name and choice in allowed
                            )
                        rows.append(
                            {
                                "id": name,
                                "stage": stage,
                                "rule": test,
                                "method": method,
                                "eligible": len(eligible),
                                "answer": choice,
                                "uncertain": int(
                                    bool(choice) and len(same[choice]) > 1
                                ),
                            }
                        )
    assert len(rows) == 540
    save(out / "selected.csv", rows)
    save(
        out / "selection-seal.csv",
        [{"file": "selected.csv", "sha256": sha(out / "selected.csv")}],
    )


def grade(notes, out):
    verify(notes, out, "selection-seal.csv", "topic-return")
    truth = {
        r["id"]: r["entity"]
        for r in csv_rows(notes / "temporal-agreement/routes-key.csv")
        if r["id"] == r["origin"]
    }
    times = {
        r["id"]: int(r["received"])
        for r in csv_rows(notes / "temporal-agreement/reports.csv")
    }
    totals = defaultdict(Counter)
    for r in csv_rows(out / "selected.csv"):
        x, y = r["id"], r["answer"]
        earlier = {k for k, v in truth.items() if v == truth[x] and times[k] < times[x]}
        assert not y or times[y] < times[x]
        totals[r["stage"], r["rule"], r["method"]].update(
            questions=1,
            possible=int(bool(earlier)),
            right=int(y in earlier),
            wrong=int(bool(y) and y not in earlier),
            missed=int(not y and bool(earlier)),
            correct_hold=int(not y and not earlier),
            mixed=int(r["uncertain"]),
            no_path=int(int(r["eligible"]) == 0),
            empty_result=int(not y and int(r["eligible"]) > 0),
        )
    save(
        out / "eligibility.csv",
        [{"stage": k, "rule": b, "method": m, **r} for (k, b, m), r in totals.items()],
    )


if __name__ == "__main__":
    s, notes, prior, out = map(Path, sys.argv[2:])
    if sys.argv[1] == "build":
        build(s, notes, prior, out)
    else:
        grade(notes, out)
