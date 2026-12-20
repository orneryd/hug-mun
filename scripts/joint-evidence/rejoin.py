"""Sensitivity to changing one time window or location. No truth key or trusted writes."""

import sys
from itertools import combinations, product
from pathlib import Path

from action_windows_tracks import worlds
from agreement_cypher import write_batches
from client import DB
from measure import save
from witness import domains, inputs, mask


class TimelineConflict(ValueError):
    """No joint history supports the proposed evidence."""


def compatible_distances(native, out, items, roads):
    times = range(
        min(r["lo"] for r in items.values()) - 1,
        max(r["hi"] for r in items.values()) + 2,
    )
    cases = [
        {"gap": g, "minutes": d}
        for g, d in product(range(len(times)), sorted(set(roads.values())))
    ]
    with DB(native / "probe", out / "durations.log") as db:
        write_batches(
            db,
            "UNWIND $batch AS z CREATE (:Travel {gap:z.gap, minutes:z.minutes})",
            cases,
        )
        rows = db.run(
            "MATCH (t:Travel) WHERE t.gap >= t.minutes RETURN t.gap,t.minutes"
        )
    assert sorted(rows) == [
        [x["gap"], x["minutes"]] for x in cases if x["gap"] >= x["minutes"]
    ]
    return set(map(tuple, rows))


def rebuild(items, roads, pool):
    bad = {
        (i, j, t, u)
        for i, j in combinations(pool, 2)
        for _, t, _ in pool[i]
        for _, u, _ in pool[j]
        if abs(t - u) < roads[items[i]["place"], items[j]["place"]]
    }
    return list(worlds(pool, bad, 0))


def splice(survivors, i, opts, place, items, roads, possible):
    for v, t, cost in opts:
        if cost:
            continue
        for rest in survivors:
            if all(
                w != v or (abs(t - u), roads[place, items[j]["place"]]) in possible
                for j, (w, u, _) in rest.items()
            ):
                yield rest | {i: (v, t, cost)}


def signature(x, keys):
    return tuple(x[j] for j in keys)


def agreements(paths):
    if not paths:
        raise TimelineConflict("NO_FEASIBLE_HISTORY")
    return {
        (i, j)
        for i, j in combinations(sorted(paths[0]), 2)
        if all(x[i][0] == x[j][0] for x in paths)
    }


def compare(old, new, i):
    before = agreements(old)
    try:
        after = agreements(new)
    except TimelineConflict as e:
        return {
            "status": str(e),
            "reopened": 0,
            "false_conflict": 0,
            "missed": 0,
            "stale": 0,
            "remote": 0,
            "gained": 0,
            "spurious": 0,
        }
    keys = sorted(old[0].keys() - {i})
    was = {signature(x, keys) for x in old}
    filtered = [x for x in new if signature(x, keys) in was]
    loss = before - after
    return {
        "status": "FEASIBLE",
        "reopened": int(len(filtered) < len(new)),
        "false_conflict": int(not filtered),
        "missed": len(new) - len(filtered),
        "stale": len(loss),
        "remote": sum(i not in pair for pair in loss),
        "gained": len(after - before),
        "spurious": len(agreements(filtered) - after) if filtered else 0,
    }


def run(s, notes, native, out):
    items, spec, roads, texts = inputs(notes, s / "repeated-events-v1/windows")
    for i, row in items.items():
        row["pattern"] = mask(row["pattern"], texts[i]["text"])
    possible = compatible_distances(native, out, items, roads)
    times = [x["received"] for x in items.values()]
    base = [a for a in spec["anchors"] if a[-1] <= min(times)]
    assert len(base) == 3
    rows = []
    places = sorted(set(spec["places"].values()))
    for stage in ("receipt", "final"):
        for i, r in items.items():
            cut = r["received"] if stage == "receipt" else max(times)
            pool = domains(items, base, roads, cut)
            old = rebuild(items, roads, pool)
            others = {k: v for k, v in pool.items() if k != i}
            rest = rebuild(items, roads, others)
            for delta, place in product([-1, 0, 1], places):
                if (delta == 0 and place == r["place"]) or r["hi"] + delta > r[
                    "received"
                ]:
                    continue
                proposal = r | {
                    "place": place,
                    "lo": r["lo"] + delta,
                    "hi": r["hi"] + delta,
                }
                changed = items | {i: proposal}
                opts = domains({i: proposal}, base, roads, cut)[i]
                new = list(splice(rest, i, opts, place, items, roads, possible))
                full = rebuild(changed, roads, domains(changed, base, roads, cut))
                keys = sorted(pool)
                assert sorted(signature(x, keys) for x in new) == sorted(
                    signature(x, keys) for x in full
                )
                kind = (
                    "clock"
                    if place == r["place"]
                    else "place"
                    if delta == 0
                    else "both"
                )
                rows.append(
                    dict(
                        stage=stage,
                        report=r["id"],
                        cut=cut,
                        kind=kind,
                        minutes=delta,
                        place=place,
                        prior=len(old),
                        rejoined=len(new),
                        **compare(old, new, i),
                    )
                )
    save(out / "scenarios.csv", rows)
    result = []
    for stage, kind in product(("receipt", "final"), ("clock", "place", "both", "all")):
        part = [
            r
            for r in rows
            if r["stage"] == stage and (kind == "all" or r["kind"] == kind)
        ]
        assert part and all(
            r["status"] in ("FEASIBLE", "NO_FEASIBLE_HISTORY") for r in part
        )
        result.append(
            dict(
                stage=stage,
                kind=kind,
                cases=len(part),
                conflicts=sum(r["status"] == "NO_FEASIBLE_HISTORY" for r in part),
                **{
                    k: sum(r[k] > 0 for r in part)
                    for k in (
                        "reopened",
                        "false_conflict",
                        "stale",
                        "remote",
                        "gained",
                        "spurious",
                    )
                },
            )
        )
    save(out / "sensitivity.csv", result)
    print(len(rows), "full comparisons passed")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
