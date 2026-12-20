"""Compare observation identity with text similarity and joint travel histories."""

import sys
from collections import Counter
from itertools import combinations
from pathlib import Path

from action_windows_tracks import worlds
from clauses import csv_rows
from identity_slots_dates import verify
from measure import save
from reader import load
from witness import conflicts, domains, inputs, mask


def run(s, notes, out):
    folder = out / "police"
    vehicle = out / "reports/vehiclesRun"
    verify(notes, vehicle, "history-seal.csv", "revision-groups")
    verify(notes, folder, "seal.csv", "event-equivalence/police")
    verify(notes, folder, "inputs.csv", "event-equivalence/police")
    cosine = load(folder / "cosine.json")
    pairs = {
        (r["first"], r["second"]): (r, cosine[idx["ab"]])
        for r, idx in zip(
            csv_rows(folder / "predictions.csv"),
            load(folder / "rows.json"),
            strict=True,
        )
    }
    order = {
        (r["stage"], r["method"], r["subject"]): r["raw"].split()
        for r in csv_rows(vehicle / "selection.csv")
    }
    items, spec, roads, texts = inputs(notes, s / "repeated-events-v1/windows")
    for i, r in items.items():
        r["pattern"] = mask(r["pattern"], texts[i]["text"])
    assert sum(len(texts[i]["text"]) + 16 for i in items) <= 16000
    bad = conflicts(items, roads, vehicle / "vehicles/native", folder)
    ticks = sorted(r["received"] for r in items.values())
    late = sorted({a[-1] for a in spec["anchors"] if a[-1] > ticks[-1]})
    proposed = []
    for stage, cut in [
        *(("arrival", t) for t in ticks),
        ("final", ticks[-1]),
        *((f"later{t}", t) for t in late),
    ]:
        pool = domains(items, spec["anchors"], roads, cut)
        paths = list(worlds(pool, bad, 0))
        assert paths
        for i, j in combinations(sorted(pool, key=lambda k: items[k]["received"]), 2):
            if stage == "arrival" and items[j]["received"] != cut:
                continue
            a, b = items[i]["id"], items[j]["id"]
            row, cos = pairs[tuple(sorted((a, b)))]
            same = [p[i][0] == p[j][0] for p in paths]
            hit = [
                x and p[i][1] == p[j][1] and items[i]["place"] == items[j]["place"]
                for x, p in zip(same, paths, strict=True)
            ]
            for method in ("Pair", "flat", "single"):
                ranking = order["arrival" if stage == "arrival" else "final", method, b]
                proposed.append(
                    {
                        "stage": stage,
                        "cut": cut,
                        "method": method,
                        "a": a,
                        "b": b,
                        "visible": int(a in ranking),
                        "cosine": cos,
                        "mutual": int(row["both"]),
                        "guard": int(row["guard"]),
                        "identity": int(any(same)),
                        "feasible": int(any(hit)),
                        "certain": int(all(hit)),
                    }
                )
    save(folder / "hypotheses.csv", proposed)


def grade(notes, out):
    folder = out / "police"
    verify(notes, folder, "paths.csv", "event-equivalence/police")
    truth = {
        r["id"]: (r["entity"], r["place"], r["truth_minute"])
        for r in csv_rows(notes / "temporal-agreement/routes-key.csv")
        if r["origin"] == r["id"]
    }
    data = csv_rows(folder / "hypotheses.csv")
    results = []
    for stage in dict.fromkeys(r["stage"] for r in data):
        for m in ("Pair", "flat", "single"):
            rows = [r for r in data if r["stage"] == stage and r["method"] == m]
            assert len(rows) == len(truth) * (len(truth) - 1) // 2
            top = {}
            for r in sorted(rows, key=lambda r: -float(r["cosine"])):
                if int(r["visible"]):
                    top.setdefault(r["b"], r["a"])
            for rule in (
                "mutual",
                "guard",
                "cosFirst",
                "identity",
                "feasible",
                "certain",
            ):
                counts = Counter()
                for r in rows:
                    yes = truth[r["a"]] == truth[r["b"]]
                    prediction = bool(int(r["visible"])) and (
                        top.get(r["b"]) == r["a"]
                        if rule == "cosFirst"
                        else bool(int(r[rule]))
                    )
                    counts[
                        "tp"
                        if prediction and yes
                        else "fp"
                        if prediction
                        else "fn"
                        if yes
                        else "tn"
                    ] += 1
                results.append(
                    {
                        "stage": stage,
                        "method": m,
                        "rule": rule,
                        "n": len(rows),
                        "visible": sum(int(r["visible"]) for r in rows),
                        **{k: counts[k] for k in ("tp", "fp", "fn", "tn")},
                    }
                )
    save(out / "sightings.csv", results)


if __name__ == "__main__":
    {"run": run, "grade": grade}[sys.argv[1]](*map(Path, sys.argv[2:]))
