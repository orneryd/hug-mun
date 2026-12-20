"""Which conditional answers change if one reported minute loses support?"""

import sys
from pathlib import Path

from action_windows_tracks import worlds
from clauses import csv_rows
from measure import save, sha
from reader import load
from witness import conflicts, domains, inputs, mask

from sensitivity import predict


def lost(prior, wider, kind):
    if (
        not prior
        or not wider
        or prior["status"] != "conditional"
        or wider["status"] != "conditional"
    ):
        raise ValueError("inconsistent inputs")
    assert prior[kind].keys() == wider[kind].keys()
    missing = []
    for k, v in prior[kind].items():
        new = wider[kind][k]
        assert new is None or v == new
        if v is not None and new is None:
            missing.append(k)
    return sorted(missing)


def run(s, notes, prior, out):
    items, spec, roads, texts = inputs(notes, s / "repeated-events-v1/windows")
    for i, r in items.items():
        r["pattern"] = mask(r["pattern"], texts[i]["text"])
    cut = max(r["received"] for r in items.values())
    all_times = {i: r | {"lo": 0, "hi": r["received"]} for i, r in items.items()}
    bad = conflicts(
        all_times, roads, prior / "reports/vehiclesRun/vehicles/native", out
    )
    wide = domains(all_times, spec["anchors"], roads, cut)
    base = domains(items, spec["anchors"], roads, cut)
    ref = out / "stress/conditional.json"
    assert sha(ref) == csv_rows(out / "stress/conditional-seal.csv")[0]["sha256"]
    old = load(ref)["clean:0"]["strict"]
    assert predict(items, list(worlds(base, bad, 0))) == old
    for i in items:
        assert set(base[i]) <= set(wide[i])
    rows = []
    for i, r in items.items():
        options = predict(items, list(worlds(base | {i: wide[i]}, bad, 0)))
        dropped = lost(old, options, "order")
        names = lost(old, options, "names")
        remote = [k for k in dropped if r["id"] not in k.split("-")]
        rows.append(
            {
                "clock": r["id"],
                "histories": options["alternatives"],
                "orders_lost": len(dropped),
                "remote_lost": len(remote),
                "remote_pairs": " ".join(remote),
                "orders": " ".join(dropped),
                "ids_lost": " ".join(names),
            }
        )
    save(out / "reliance.csv", rows)
    for field in ("orders", "remote_pairs", "ids_lost"):
        print(field, len(set().union(*(r[field].split() for r in rows))))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
