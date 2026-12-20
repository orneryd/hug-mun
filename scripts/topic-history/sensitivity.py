"""Counterfactual evidence. A feasible assignment is only a conditional answer."""

import json
import sys
from collections import defaultdict
from functools import lru_cache
from itertools import combinations
from pathlib import Path

from action_windows_tracks import compare, worlds
from clauses import csv_rows
from measure import save, sha
from witness import conflicts, domains, inputs, mask


def shifts(exact):
    return [()] + [((i, d),) for i in exact for d in (-1, 1)]


def combine(a, b):
    merged = defaultdict(int)
    for i, d in a + b:
        merged[i] += d
    return tuple(sorted((i, d) for i, d in merged.items() if d))


def bounds(values):
    vals = set(values)
    if not vals:
        raise ValueError("empty history set")
    return vals.pop() if len(vals) == 1 else None


def predict(items, choices):
    if not choices:
        return {"status": "conflict", "alternatives": 0, "names": {}, "order": {}}
    ordered = sorted(items)
    # One representative per distinct tuple of minutes is enough for order.
    times = {tuple(w[i][1] for i in ordered) for w in choices}
    return {
        "status": "conditional",
        "alternatives": len(choices),
        "names": {items[i]["id"]: bounds(w[i][0] for w in choices) for i in ordered},
        "order": {
            items[ordered[i]]["id"] + "-" + items[ordered[j]]["id"]: bounds(
                compare(t[i], t[j]) for t in times
            )
            for i, j in combinations(range(len(ordered)), 2)
        },
    }


def run(s, notes, prior, out, error=1):
    items, spec, roads, texts = inputs(notes, s / "repeated-events-v1/windows")
    for i, r in items.items():
        r["pattern"] = mask(r["pattern"], texts[i]["text"])
    exact = [i for i, r in items.items() if r["lo"] == r["hi"]]
    cut = max(r["received"] for r in items.values())
    wide = {
        i: (
            r
            | {"lo": r["lo"] - error - 1, "hi": min(r["hi"] + error + 1, r["received"])}
        )
        if i in exact
        else r
        for i, r in items.items()
    }
    bad = conflicts(wide, roads, prior / "reports/vehiclesRun/vehicles/native", out)
    pool = domains(wide, spec["anchors"], roads, cut)

    @lru_cache(maxsize=48)
    def options(delta):
        change = dict(delta)
        use = {
            i: [
                a
                for a in rows
                if i not in exact or a[1] == items[i]["lo"] + change.get(i, 0)
            ]
            for i, rows in pool.items()
        }
        return list(worlds(use, bad, 0))

    observed = {}
    for shift in shifts(exact):
        damage = tuple((i, d * error) for i, d in shift)
        if any(items[i]["lo"] + d > items[i]["received"] for i, d in damage):
            continue
        name = items[damage[0][0]]["id"] if damage else "clean"
        d = damage[0][1] if damage else 0
        # The second pass considers the same alternatives for every input.
        strict = options(damage)
        combined = [
            w
            for candidate in shifts(exact)
            for w in options(combine(damage, candidate))
        ]
        observed[f"{name}:{d}"] = {
            "strict": predict(items, strict),
            "bounded": predict(items, combined),
        }
    path = out / "conditional.json"
    path.write_text(json.dumps(observed, sort_keys=True))
    save(out / "conditional-seal.csv", [{"file": path.name, "sha256": sha(path)}])


def grade(notes, out):
    file = out / "conditional.json"
    assert sha(file) == csv_rows(out / "conditional-seal.csv")[0]["sha256"]
    truth = {
        r["id"]: r
        for r in csv_rows(notes / "temporal-agreement/routes-key.csv")
        if r["origin"] == r["id"]
    }
    results = []
    for scenario, methods in json.loads(file.read_text()).items():
        name, delta = scenario.split(":")
        for mode, state in methods.items():
            row = {
                "report": name,
                "minutes": delta,
                "method": mode,
                "status": state["status"],
                "alternatives": state["alternatives"],
            }
            for key in ("names", "order"):
                wrong = []
                correct = 0
                for x, value in state[key].items():
                    if value is None:
                        continue
                    if key == "names":
                        target = truth[x]["entity"]
                    else:
                        target = compare(
                            *(int(truth[i]["truth_minute"]) for i in x.split("-"))
                        )
                    if value == target:
                        correct += 1
                    else:
                        wrong.append(x)
                n = 18 if key == "names" else 153
                assert len(state[key]) == (0 if state["status"] == "conflict" else n)
                row.update(
                    {
                        key + "_right": correct,
                        key + "_wrong": len(wrong),
                        key + "_held": n - correct - len(wrong),
                        key + "_errors": " ".join(wrong),
                    }
                )
            results.append(row)
    save(out / "challenges.csv", results)
    for m in ("strict", "bounded"):
        part = [r for r in results if r["method"] == m and r["report"] != "clean"]
        print(
            m,
            len(part),
            sum(r["status"] == "conflict" for r in part),
            sum(r["order_wrong"] > 0 for r in part),
            sum(r["names_wrong"] > 0 for r in part),
        )


if __name__ == "__main__":
    s, notes, prior, out = map(Path, sys.argv[1:])
    run(s, notes, prior, out)
    grade(notes, out)
    extra = out / "outside"
    extra.mkdir()
    run(s, notes, prior, extra, 2)
    grade(notes, extra)
