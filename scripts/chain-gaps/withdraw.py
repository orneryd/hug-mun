"""Stress the fixed-vote assumption by re-solving after deleting one report."""

import sys
from pathlib import Path

from action_windows_tracks import worlds
from clauses import csv_rows
from identity_slots_dates import verify
from measure import save
from witness import conflicts, domains, inputs, mask

from sightings import color, leads


def run(s, notes, prior, out):
    verify(notes, out, "lead-seal.csv", "chain-gaps")
    verify(notes, prior, "identity-seal.csv", "clarify")
    vehicle = prior / "vehiclesRun"
    verify(notes, vehicle, "history-seal.csv", "revision-groups")
    items, spec, roads, texts = inputs(notes, s / "repeated-events-v1/windows")
    paint = {}
    for i, row in items.items():
        row["pattern"] = mask(row["pattern"], texts[i]["text"])
        paint[row["id"]] = color(texts[i]["text"])
    bad = conflicts(items, roads, vehicle / "vehicles/native", out)
    cuts = {
        (r["stage"], r["subject"]): int(r["cut"])
        for r in csv_rows(prior / "identities.csv")
    }
    ranking = {
        (r["stage"], r["subject"]): r["raw"].split()
        for r in csv_rows(vehicle / "selection.csv")
        if r["method"] == "Pair"
    }
    rows = []
    for r in csv_rows(out / "leads.csv"):
        if r["method"] != "Pair" or r["test"] != "ambiguous" or not r["stable"]:
            continue
        stage, k = r["stage"], r["subject"]
        order = ranking["arrival" if stage == "arrival" else "final", k]
        original = domains(items, spec["anchors"], roads, cuts[stage, k])
        for removed in [None, *original]:
            name = items[removed]["id"] if removed is not None else ""
            if name == k:
                continue
            current = {i: v for i, v in original.items() if i != removed}
            paths = list(worlds(current, bad, 0))
            assert paths
            pool = {items[i]["id"]: sorted({p[i][0] for p in paths}) for i in current}
            a, b, support = leads(
                k, pool[k], pool, [x for x in order if x != name], paint
            )
            if removed is None:
                assert (
                    a == b == r["stable"]
                    and " ".join(x for x, v in support) == r["evidence"]
                )
                continue
            rows.append(
                {
                    "stage": stage,
                    "target": k,
                    "dropped": name,
                    "worlds": len(paths),
                    "options": " ".join(pool[k]),
                    "original": r["stable"],
                    "one": a,
                    "stable": b,
                    "support": len(support),
                }
            )
    save(out / "withdraw.csv", rows)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
