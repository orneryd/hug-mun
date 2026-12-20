"""Enumerate counterexamples and test synthetic replies without an answer key."""

import sys
from itertools import combinations
from pathlib import Path

from action_windows_tracks import worlds
from clauses import csv_rows
from measure import save
from witness import conflicts, domains, inputs, mask


def separate_one(paths, subject):
    # Every other assignment and even the minute for this report must coincide.
    lookup = {}
    out = set()
    for i, path in enumerate(paths):
        key = tuple(
            (j, t, None if j == subject else v) for j, (v, t, _) in sorted(path.items())
        )
        v = path[subject][0]
        for w, n in lookup.get(key, {}).items():
            if v != w:
                out.add((min(v, w), max(v, w), n, i))
        lookup.setdefault(key, {})[v] = i
    return sorted(out)


def resolve(table, reply):
    return [
        s
        for s, fields in table.items()
        if all(fields[k] == v for k, v in reply.items())
    ]


def run(s, notes, out):
    items, spec, roads, texts = inputs(notes, s / "repeated-events-v1/windows")
    for i, r in items.items():
        r["pattern"] = mask(r["pattern"], texts[i]["text"])
    final = max(r[-1] for r in spec["anchors"])
    tags = {v: t for v, t, *_ in spec["anchors"]}
    bad = conflicts(items, roads, out / "vehiclesRun/vehicles/native", out)
    paths = list(worlds(domains(items, spec["anchors"], roads, final), bad, 0))
    keys = sorted(items)
    ambiguous = [k for k in keys if len({w[k][0] for w in paths}) > 1]
    witnesses = []
    for k in ambiguous:
        found = separate_one(paths, k)
        for a, b in combinations(sorted({w[k][0] for w in paths}), 2):
            matches = [(i, j) for x, y, i, j in found if (x, y) == (a, b)]
            witnesses.append(
                {
                    "report": items[k]["id"],
                    "left": a,
                    "right": b,
                    "fixed_clock_examples": len(matches),
                    "example_minute": paths[matches[0][0]][k][1] if matches else "",
                }
            )
    save(out / "witnesses.csv", witnesses)
    options = [
        x
        for x in csv_rows(out / "identities.csv")
        if x["stage"] == f"later{final}" and x["ask"]
    ]
    positions = {
        x["subject"]: [
            int(f.split(".tag")[-1]) - 1 for f in x["ask"].split("|") if " " not in f
        ]
        for x in options
    }
    table = {}
    for w in paths:
        row = {}
        for i in ambiguous:
            name = items[i]["id"]
            for j in positions[name]:
                row[name, j] = tags[w[i][0]][j]
        sig = tuple(w[i][0] for i in keys)
        assert table.setdefault(sig, row) == row
    rows = []
    for count in (1, 2):
        n = correct = miss = wrong = total = detected = 0
        for target, fields in table.items():
            reply = {k: v for k, v in fields.items() if k[1] in positions[k[0]][:count]}
            assert len(reply) == len(ambiguous) * count
            correct += resolve(table, reply) == [target]
            n += 1
            for k, v in reply.items():
                for alt in sorted({x[k] for x in table.values()} - {v}):
                    total += 1
                    hits = resolve(table, reply | {k: alt})
                    assert target not in hits
                    detected += not hits
                    wrong += len(hits) == 1
                    miss += len(hits) > 1
        rows.append(
            {
                "fields_per_report": count,
                "assignments": n,
                "clean_unique": correct,
                "substitutions": total,
                "conflicts": detected,
                "wrong_unique": wrong,
                "ambiguous": miss,
            }
        )
    save(out / "simulated.csv", rows)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
