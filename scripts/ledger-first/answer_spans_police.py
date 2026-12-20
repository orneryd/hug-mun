"""Remove late sightings in every combination, keeping initial registry membership."""

import sys
from itertools import combinations
from pathlib import Path

from action_windows_revision import mask
from action_windows_tracks import conflicts, domains, inputs
from clauses import csv_rows
from focus_witness import history
from intact_police import explain, options
from measure import save


def subsets(items, anchors):
    first = min(r["received"] for r in items.values())
    initial = [a for a in anchors if a[-1] <= first]
    late = [a for a in anchors if a[-1] > first]
    assert {a[0] for a in anchors} == {a[0] for a in initial}
    assert len(late) == len({a[-1] for a in late})
    for n in range(len(late) + 1):
        for group in combinations(late, n):
            yield tuple(sorted(a[-1] for a in group)), [*initial, *group]


def project(notes, windows, lab):
    out = lab / "police"
    items, spec, roads, texts = inputs(notes, windows)
    for i, r in items.items():
        r["pattern"] = mask(r["pattern"], texts[i]["text"])
    bad = conflicts(items, roads, lab / "native", out)
    final = max(
        [x[-1] for x in spec["anchors"]] + [r["received"] for r in items.values()]
    )
    decisions = []
    prior = {}
    last = max(r["received"] for r in items.values())
    for group, anchors in subsets(items, spec["anchors"]):
        label = "+".join(map(str, group)) or "none"
        table = {}
        for cut in sorted({r["received"] for r in items.values()} | {final}):
            active = tuple(x for x in group if x <= cut)
            key = (cut, active)
            if key not in prior:
                count, mapping = history(items, {"anchors": anchors}, roads, bad, cut)
                prior[key] = {
                    k: {v for v, _, _ in values} for k, values in mapping.items()
                }
                assert count
                for (old, seen), previous in prior.items():
                    if old == cut and set(seen) <= set(active):
                        assert all(ids <= previous[k] for k, ids in prior[key].items())
            for r in items.values():
                if cut == r["received"] or cut == final:
                    stage = "final" if cut == final else "arrival"
                    ids = prior[key][r["id"]]
                    table[stage, r["id"]] = ids
                    decisions.append(
                        {
                            "stage": stage,
                            "updates": label,
                            "report": r["id"],
                            "cut": cut,
                            "possible": " ".join(sorted(ids)),
                        }
                    )
        assert last < final and len(table) == 2 * len(items)
    save(out / "choices.csv", decisions)
    initial = next(subsets(items, spec["anchors"]))[1]
    rows = []
    for i, r in items.items():
        name = r["id"]
        cuts = sorted(
            c
            for (c, updates), mapping in prior.items()
            if not updates and name in mapping
        )
        first = next((c for c in cuts if len(prior[c, ()][name]) == 1), None)
        cut = first if first is not None else final
        pool = domains(items, initial, roads, cut)
        alone, full, solutions = explain(pool, bad, i)
        assert full == prior[cut, ()][name]
        required = []
        if cut > r["received"] and first is not None:
            for j in pool:
                if j != i and len(options(pool, bad, i, set(pool) - {i, j})) > 1:
                    assert all(j in subset for subset in solutions)
                    required.append(items[j]["id"])
            new = {j for j in pool if items[j]["received"] == cut}
            assert all(new.intersection(subset) for subset in solutions)
        rows.append(
            {
                "report": name,
                "received": r["received"],
                "first_unique": first,
                "examined": cut,
                "alone": len(alone),
                "options": len(full),
                "minimum_other": len(solutions[0]),
                "smallest": " | ".join(
                    " ".join(items[k]["id"] for k in subset) for subset in solutions
                ),
                "necessary_at_delayed_resolution": " ".join(sorted(required)),
            }
        )
    save(out / "support.csv", rows)


def score(notes, out):
    truth = {
        r["id"]: r["entity"]
        for r in csv_rows(notes / "temporal-agreement/routes-key.csv")
        if r["id"] == r["origin"]
    }
    rows = csv_rows(out / "choices.csv")
    result = []
    for stage in ("arrival", "final"):
        for label in dict.fromkeys(r["updates"] for r in rows):
            cases = {
                r["report"]: r["possible"].split()
                for r in rows
                if (r["stage"], r["updates"]) == (stage, label)
            }
            assert cases.keys() == truth.keys()
            result.append(
                {
                    "stage": stage,
                    "updates": label,
                    "right": sum(ids == [truth[k]] for k, ids in cases.items()),
                    "wrong": sum(
                        len(ids) == 1 and truth[k] not in ids
                        for k, ids in cases.items()
                    ),
                    "ambiguous": sum(len(ids) > 1 for ids in cases.values()),
                    "withheld": sum(len(ids) != 1 for ids in cases.values()),
                    "conflicts": sum(not ids for ids in cases.values()),
                    "excluded": sum(truth[k] not in ids for k, ids in cases.items()),
                }
            )
    save(out / "sightings.csv", result)


if __name__ == "__main__":
    {"project": project, "score": score}[sys.argv[1]](*map(Path, sys.argv[2:]))
