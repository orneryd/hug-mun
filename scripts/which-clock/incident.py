"""Compare two clocks on the fictional fixture. Isolate the authored key."""

import sys
from collections import Counter
from itertools import combinations
from pathlib import Path

from action_windows_tracks import compare, worlds
from clauses import csv_rows
from identity_slots_dates import verify
from measure import save, sha
from witness import conflicts, domains, inputs, mask


def invariant(histories, i, j):
    options = {compare(w[i][1], w[j][1]) for w in histories}
    if not options:
        raise ValueError("infeasible history")
    return str(next(iter(options))) if len(options) == 1 else "U"


def prepare(s, prior, notes, out):
    raw = prior / "reports"
    vehicle = raw / "vehiclesRun"
    verify(notes, vehicle, "history-seal.csv", "revision-groups")
    verify(notes, raw, "identity-seal.csv", "clarify")
    items, spec, roads, texts = inputs(notes, s / "repeated-events-v1/windows")
    for i, r in items.items():
        r["pattern"] = mask(r["pattern"], texts[i]["text"])
    assert sum(16 + len(texts[i]["text"]) for i in items) <= 16000
    bad = conflicts(items, roads, vehicle / "vehicles/native", out)
    expected = {(r["stage"], r["subject"]): r for r in csv_rows(raw / "identities.csv")}
    ranks = {
        (r["stage"], r["method"], r["subject"]): r["raw"].split()
        for r in csv_rows(vehicle / "selection.csv")
    }
    pairs = []
    for stage, cut in sorted({(k[0], int(v["cut"])) for k, v in expected.items()}):
        pool = domains(items, spec["anchors"], roads, cut)
        hist = list(worlds(pool, bad, 0))
        ids = {i: items[i]["id"] for i in pool}
        possible = {i: {w[i][0] for w in hist} for i in pool}
        for i, name in ids.items():
            if stage == "arrival" and items[i]["received"] != cut:
                continue
            assert possible[i] == set(expected[stage, name]["possible"].split())
            for arm in ("Pair", "flat", "single"):
                order = ranks["arrival" if stage == "arrival" else "final", arm, name]
                if len(pool) == 2 and arm != "flat":
                    assert not order  # A two-edge path has no third observation.
                else:
                    assert set(order) == set(ids.values()) - {name}
        for i, j in combinations(sorted(pool), 2):
            a, b = (items[k]["received"] for k in (i, j))
            if stage == "arrival" and max(a, b) != cut:
                continue
            reachable = stage != "arrival" or len(pool) >= 3
            pairs.append(
                {
                    "guided": int(reachable),
                    "stage": stage,
                    "cut": cut,
                    "a": ids[i],
                    "b": ids[j],
                    "worlds": len(hist),
                    "uncertain": int(max(len(possible[i]), len(possible[j])) > 1),
                    "received": compare(a, b),
                    "incident": invariant(hist, i, j),
                }
            )
    assert len(pairs) == 5 * 153
    save(out / "clocks.csv", pairs)
    save(
        out / "seal.csv",
        [
            {"file": f, "sha256": sha(out / f)}
            for f in ("clocks.csv", "cards.csv", "neighbors.csv")
        ],
    )


def grade(notes, out):
    for r in csv_rows(out / "seal.csv"):
        assert sha(out / r["file"]) == r["sha256"]
    truth = {
        r["id"]: int(r["truth_minute"])
        for r in csv_rows(notes / "temporal-agreement/routes-key.csv")
    }
    rows = csv_rows(out / "clocks.csv")
    table = []
    for stage in sorted({r["stage"] for r in rows}):
        for subset in ("all", "uncertain"):
            batch = [
                r
                for r in rows
                if r["stage"] == stage and (subset == "all" or int(r["uncertain"]))
            ]
            for clock in ("received", "incident", "guided"):
                counts = Counter()
                for r in batch:
                    target = compare(truth[r["a"]], truth[r["b"]])
                    if clock == "guided" and not int(r["guided"]):
                        counts["unknown"] += 1
                        continue
                    value = r["incident" if clock == "guided" else clock]
                    if value == "U":
                        counts["unknown"] += 1
                    elif int(value) == target:
                        counts["correct"] += 1
                    else:
                        counts["tie_error" if not target else "reversed"] += 1
                assert counts.total() == len(batch)
                table.append(
                    dict(
                        stage=stage,
                        subset=subset,
                        clock=clock,
                        pairs=len(batch),
                        **{
                            k: counts[k]
                            for k in ("correct", "unknown", "reversed", "tie_error")
                        },
                    )
                )
    save(out / "incident.csv", table)


if __name__ == "__main__":
    root, old, notes, out = map(Path, sys.argv[1:])
    prepare(root, old, notes, out)
    grade(notes, out)
