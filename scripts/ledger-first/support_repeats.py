"""Exploratory provenance sensitivity. No answer scoring or natural independence labels."""

import json
import sys
from collections import defaultdict
from pathlib import Path

from assertion_trial import read_index
from clauses import LIMIT, csv_rows
from measure import save, sha
from reader import load
from referent_trial import bind
from support_paths import case, check, decide, leaf, path
from support_trial import evidence, signature


def repeat_cases(prior, lab):
    for inv in csv_rows(prior / "inventory.csv"):
        scope = inv["scope"]
        store = lab / "store" / (scope + ".json")
        state = load(store)
        assert not state["states"]
        view = bind(read_index(prior, inv), state["registries"]["abstract"], True)
        groups = defaultdict(list)
        for group in view.values():
            for x in group:
                groups[signature(x)].append(x)
        for key, xs in groups.items():
            if len(xs) < 2:
                continue
            evidence_by_id = {k: v for x in xs for k, v in evidence(x).items()}
            for target in xs:
                row = {
                    "scope": scope,
                    "claim": key,
                    "withdrawn": target["key"],
                    "n": len(xs),
                    "turns": len({x["turn"] for x in xs}),
                }
                tested = []
                for policy in ("shared", "turn", "unknown"):
                    origins = {
                        k: {"shared": "user", "turn": str(t), "unknown": ""}[policy]
                        for k, (t, _) in evidence_by_id.items()
                    }
                    p = [
                        path(key, *(leaf(k, origins[k]) for k in evidence(x)))
                        for x in xs
                    ]
                    version = target["key"]
                    assert version in origins
                    t = case(key, [leaf(version, origins[version])], p)
                    assert (
                        len(json.dumps([t, evidence_by_id], ensure_ascii=False))
                        <= LIMIT
                    )
                    row[policy] = decide(t)
                    tested.append(t)
                yield row, tested


def noise(rows, tests):
    for row, t in zip(rows, tests, strict=True):
        if row["group"] not in {"retelling", "independent"}:
            continue
        witness = t["paths"][-1]
        (single,) = witness["leaves"]
        source = t["changed"][0]["origin"]
        if row["group"] == "retelling":
            variants = [("hidden common source", "external")]
        else:
            variants = [("merged sources", source), ("missing origin", "")]
        for fault, label in variants:
            revised = path(witness["value"], leaf(single["version"], label))
            trial = t | {"paths": [*t["paths"][:-1], revised]}
            size = int(row["chars"]) - len(single["origin"]) + len(label)
            assert size <= LIMIT
            yield (
                {
                    "name": row["name"],
                    "kind": row["kind"],
                    "withdrawn": row["withdrawn"],
                    "fault": fault,
                    "expected": row["expected"],
                    "actual": decide(trial),
                    "chars": size,
                },
                trial,
            )


def run(prior, lab, notes):
    for x in csv_rows(lab / "inventory.csv"):
        assert sha(lab / "store" / (x["scope"] + ".json")) == x["sha"]
    rows, tests = [], []
    for r, ts in repeat_cases(prior, lab):
        rows.append(r)
        tests.extend(ts)
    check(tests)
    save(notes / "repeats.csv", rows)
    print(
        "repeats",
        len(rows),
        {k: sum(r[k] == "keep" for r in rows) for k in ("shared", "turn", "unknown")},
    )
    rows, tests = [], []
    for r, t in noise(
        csv_rows(notes / "interventions.csv"),
        load(lab / "support-cases.json")["counterfactual"],
    ):
        rows.append(r)
        tests.append(t)
    check(tests)
    save(notes / "noise.csv", rows)
    print(
        "faults",
        len(rows),
        "false keeps",
        sum(r["actual"] == "keep" != r["expected"] for r in rows),
        "lost",
        sum(r["actual"] != "keep" == r["expected"] for r in rows),
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
