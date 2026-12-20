"""Select a distinguishing observation without consulting simulated truth keys."""

import sys
from collections import defaultdict
from pathlib import Path

from action_windows_revision import mask
from action_windows_tracks import conflicts, domains, inputs, worlds
from agreement_cypher import write_batches
from clauses import csv_rows
from client import DB
from measure import save
from prewrite import STUDY as PRIOR

READ = """MATCH (s:Possibilities)-[:ALLOWS]->(a:Alternative)
WHERE s.lo <= $cut AND $cut < s.hi
RETURN s.report,a.vehicle,a.minute,a.tag"""


def separate(rows, field):
    """Do all outcomes of the proposed observation select one identity each?"""
    groups = defaultdict(set)
    for vehicle, minute, tag in rows:
        value = minute if field == 0 else tag[field - 1]
        if value in (None, "?", ""):
            return {}
        groups[value].add(vehicle)
    return dict(groups)


def ask(rows):
    if not rows:
        raise ValueError("no feasible history")
    sizes = {len(tag) for _, _, tag in rows}
    if len(sizes) != 1:
        raise ValueError("inconsistent identifier width")
    if len({r[0] for r in rows}) < 2:
        return []
    fields = []
    for i in range(sizes.pop() + 1):
        groups = separate(rows, i)
        if groups and all(len(ids) == 1 for ids in groups.values()):
            fields.append(i)
    return fields


def decide(active, groups, value):
    if value is None:
        return active
    return active & groups.get(value, set())


def history(items, spec, roads, bad, cut):
    tags = {}
    for v, tag, _, _, seen in spec["anchors"]:
        if seen <= cut:
            assert tags.setdefault(v, tag) == tag
    options = defaultdict(set)
    count = 0
    for path in worlds(domains(items, spec["anchors"], roads, cut), bad, 0):
        count += 1
        for i, (v, t, _) in path.items():
            options[items[i]["id"]].add((v, t, tags[v]))
    if not count:
        raise ValueError("inconsistent history")
    return count, dict(options)


def snapshots(exe, out, cuts, states):
    snapshots = []
    branches = []
    for j, cut in enumerate(cuts):
        hi = cuts[j + 1] if j + 1 < len(cuts) else cut + 1
        for k, values in sorted(states[cut].items()):
            key = len(snapshots)
            snapshots.append({"key": key, "report": k, "lo": cut, "hi": hi})
            for v, t, tag in sorted(values):
                branches.append({"key": key, "vehicle": v, "minute": t, "tag": tag})
    with DB(exe, out / "states.log") as db:
        db.run(
            "CREATE CONSTRAINT possibility_key FOR (s:Possibilities) REQUIRE s.uid IS NODE KEY"
        )
        db.run(
            "CREATE CONSTRAINT snapshot_time FOR (s:Possibilities) REQUIRE temporal.epoch(s.lo,s.hi) GROUP BY s.report"
        )
        write_batches(
            db,
            """UNWIND $batch AS x CREATE (:Possibilities {
        uid:x.key,report:x.report,lo:x.lo,hi:x.hi})""",
            snapshots,
        )
        write_batches(
            db,
            """UNWIND $batch AS x MATCH (s:Possibilities {uid:x.key})
        CREATE (s)-[:ALLOWS]->(:Alternative {vehicle:x.vehicle,minute:x.minute,tag:x.tag})""",
            branches,
        )
        table = {}
        for cut in [cuts[0] - 1, *cuts, cuts[-1] + 1]:
            got = db.run(READ, {"cut": cut})
            expected = [
                [k, *r] for k, rows in states.get(cut, {}).items() for r in rows
            ]
            assert sorted(got) == sorted(expected)
            for key, v, t, tag in got:
                table.setdefault((cut, key), []).append((v, t, tag))
    return table


def run(notes, windows, base, out):
    items, spec, roads, texts = inputs(notes, windows)
    for i, r in items.items():
        r["pattern"] = mask(r["pattern"], texts[i]["text"])
    bad = conflicts(items, roads, base, out)
    final = max(
        [x[-1] for x in spec["anchors"]] + [r["received"] for r in items.values()]
    )
    cuts = sorted(
        {r["received"] for r in items.values()}
        | {
            a[-1]
            for a in spec["anchors"]
            if a[-1] >= min(r["received"] for r in items.values())
        }
    )
    counts, states = {}, {}
    for cut in cuts:
        counts[cut], states[cut] = history(items, spec, roads, bad, cut)
    table = snapshots(base / "probe", out, cuts, states)
    trials, decisions = [], []
    for stage in ("arrival", "final"):
        for r in items.values():
            key = r["id"]
            cut = r["received"] if stage == "arrival" else final
            rows = sorted(table[cut, key])
            active = {x[0] for x in rows}
            fields = ask(rows)
            positions = [i for i in fields if i]
            first = positions[0] if positions else None
            decisions.append(
                {
                    "stage": stage,
                    "report": key,
                    "cut": cut,
                    "histories": counts[cut],
                    "options": len(active),
                    "choice": next(iter(active)) if len(active) == 1 else "",
                    "exact_time": int(0 in fields),
                    "first": first or "",
                    "positions": " ".join(map(str, positions)),
                }
            )
            if len(active) == 1:
                continue
            for field in [0] + positions[:1]:
                groups = separate(rows, field)
                for actual in sorted(active):
                    for value in sorted(groups):
                        correct = actual in groups[value]
                        result = decide(active, groups, value)
                        trials.append(
                            {
                                "stage": stage,
                                "report": key,
                                "field": field,
                                "actual": actual,
                                "value": value,
                                "compatible": int(correct),
                                "remaining": len(result),
                                "resolved": int(result == {actual}),
                                "wrong": int(len(result) == 1 and actual not in result),
                                "conflict": int(not result),
                            }
                        )
                        if correct:
                            assert actual in result
                        if field:
                            assert len(result) == 1 and (actual in result) == correct
                assert decide(active, groups, None) == active
                assert decide(active, groups, "unrecognized") == set()
    assert len(decisions) == 36
    save(out / "observations.csv", decisions)
    save(out / "simulations.csv", trials)


def score(notes, out):
    reference = {
        r["id"]: r["entity"]
        for r in csv_rows(notes / "temporal-agreement/routes-key.csv")
        if r["id"] == r["origin"]
    }
    prior = {r["name"]: r for r in csv_rows(notes / PRIOR / "extra/cases.csv")}
    summary = []
    for stage in ("arrival", "final"):
        rows = [r for r in csv_rows(out / "observations.csv") if r["stage"] == stage]
        assert len(rows) == len(reference) == 18 and {r["report"] for r in rows} == set(
            reference
        )
        for r in rows:
            expected = prior[stage + "-" + r["report"]]
            assert (r["histories"], r["options"], r["cut"]) == (
                expected["worlds"],
                expected["vehicles"],
                expected["cut"],
            )
        summary.append(
            {
                "stage": stage,
                "right": sum(r["choice"] == reference[r["report"]] for r in rows),
                "wrong": sum(
                    bool(r["choice"]) and r["choice"] != reference[r["report"]]
                    for r in rows
                ),
                "ambiguous": sum(int(r["options"]) > 1 for r in rows),
                "withheld": sum(not r["choice"] for r in rows),
                "conflicts": sum(r["options"] == "0" for r in rows),
                "time_separates": sum(int(r["exact_time"]) for r in rows),
                "character_separates": sum(bool(r["first"]) for r in rows),
            }
        )
    save(out / "witness.csv", summary)


if __name__ == "__main__":
    {"run": run, "score": score}[sys.argv[1]](*map(Path, sys.argv[2:]))
