"""Compute distinguishing questions before opening any identity key."""

import sys
from itertools import combinations
from pathlib import Path

from action_windows_tracks import worlds
from clauses import csv_rows
from identity_slots_dates import verify
from measure import save, sha
from witness import conflicts, domains, inputs, mask


def separate(values, labels):
    """One fixed choice of fields. No prior over the remaining worlds."""
    keys = sorted(values)
    n = len(set(labels))
    assert n > 0 and all(len(v) == len(labels) for v in values.values())
    if n == 1:
        return [()]

    def enough(fields):
        seen = {}
        for i, label in enumerate(labels):
            point = tuple(values[k][i] for k in fields)
            if seen.setdefault(point, label) != label:
                return False
        return True

    keys = [k for k in keys if len(set(values[k])) > 1]
    for length in range(1, len(keys) + 1):
        valid = [option for option in combinations(keys, length) if enough(option)]
        if valid:
            return valid
    return []


def run(s, notes, out):
    vehicle = out / "vehiclesRun"
    verify(notes, vehicle, "history-seal.csv", "revision-groups")
    old = {
        (r["stage"], r["subject"]): r["names"]
        for r in csv_rows(vehicle / "selection.csv")
        if r["method"] == "Pair"
    }
    items, spec, roads, texts = inputs(notes, s / "repeated-events-v1/windows")
    for i, r in items.items():
        r["pattern"] = mask(r["pattern"], texts[i]["text"])
    bad = conflicts(items, roads, vehicle / "vehicles/native", out)
    base = spec["anchors"]
    tags = {v: tag for v, tag, _, _, _ in base}
    assert all(tags[v] == tag for v, tag, _, _, _ in base)
    last = max(r["received"] for r in items.values())
    late = sorted({a[-1] for a in base if a[-1] > last})
    answers = []
    probes = []
    for tick in sorted(r["received"] for r in items.values()) + [last] + late:
        # Capture the last report twice, first as its own receipt then as a common cutoff.
        receipt = len(answers) < len(items)
        stage = "arrival" if receipt else "final" if tick == last else f"later{tick}"
        pool = domains(items, base, roads, tick)
        paths = list(worlds(pool, bad, 0))
        assert paths
        all_values = {}
        for i in pool:
            if receipt and items[i]["received"] != tick:
                continue
            name = items[i]["id"]
            ids = [x[i][0] for x in paths]
            labels = sorted(set(ids))
            if stage in ("arrival", "final"):
                assert old[stage, name] == " ".join(labels)
            missing = {
                f"{name}.tag{j + 1}": [tags[v][j] for v in ids]
                for j, c in enumerate(items[i]["pattern"])
                if c == "?"
            }
            local = separate(missing, ids)
            assert local
            time_ok = separate({"minute": [x[i][1] for x in paths]}, ids)
            answers.append(
                {
                    "stage": stage,
                    "cut": tick,
                    "subject": name,
                    "worlds": len(paths),
                    "possible": " ".join(labels),
                    "ask": "|".join(" ".join(x) for x in local),
                    "time_suffices": int(bool(time_ok) and len(labels) > 1),
                }
            )
            if len(labels) > 1:
                all_values.update(missing)
        if not receipt:
            signatures = [tuple(x[i][0] for i in pool) for x in paths]
            options = separate(all_values, signatures)
            assert options
            probes.append(
                {
                    "stage": stage,
                    "cut": tick,
                    "worlds": len(paths),
                    "identities": len(set(signatures)),
                    "min_fields": len(options[0]),
                    "options": len(options),
                    "example": " ".join(options[0]),
                }
            )
    assert len(answers) == 18 * (2 + len(late))
    save(out / "identities.csv", answers)
    save(out / "probes.csv", probes)
    save(
        out / "identity-seal.csv",
        [
            {"file": name, "sha256": sha(out / name)}
            for name in ("identities.csv", "probes.csv")
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
