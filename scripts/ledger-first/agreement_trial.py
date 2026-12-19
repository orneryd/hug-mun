"""Authored controls, sensitivity analysis and parity with Lean."""

import re
import sys
from collections import Counter
from datetime import UTC, datetime, timedelta
from itertools import product
from pathlib import Path

from agreement_logic import Graph, claim, key, name_key, permit, resolve, visible
from agreement_time import Report, normalize, reconcile
from clauses import csv_rows
from client import DB
from measure import save, sha
from neighbor_trial import proof
from reader import load


def aliases(f, prior, out):
    marker = re.compile(
        r"\b(?:a\.?k\.?a|also known as|go(?:es)? by the name|nickname(?:d)?|call me)\b",
        re.IGNORECASE,
    )
    rows = []
    for item in csv_rows(prior / "inventory.csv"):
        path = f / "inputs" / (item["scope"] + ".json")
        assert sha(path) == item["input"]
        raw = load(path)
        rows.append(
            {
                "scope": item["scope"],
                "turns": len(raw),
                "marker_turns": sum(bool(marker.search(t)) for _, t in raw),
            }
        )
    save(out / "markers.csv", rows)
    print(
        "lexical screen",
        sum(x["marker_turns"] for x in rows),
        sum(x["turns"] for x in rows),
    )


def graph_cases(lab, out):
    sasha = name_key("home", "Sasha", "person")
    full = name_key("home", "Alexander", "person")
    color = key("home", "item-1", "observed", "color")
    other = color | {"subject": "item-2"}
    where = color | {"field": "place"}
    reports = [
        claim(full, "person-1", 0, 100, 1, 100),
        claim(sasha, "person-1", 0, 100, 1, 100, False),
        claim(sasha, "person-1", 0, 100, 2, 100),
        claim(sasha, "person-2", 10, 30, 3, 4),
        claim(sasha | {"scope": "work"}, "person-3", 0, 100, 1, 100),
        claim(name_key("home", "Lex", "person"), "person-2", 0, 100, 1, 100),
        claim(color, "green", 0, 20, 1, 100),
        claim(color, "blue", 0, 20, 2, 4),
        claim(color, "green", 0, 20, 4, 100),
        claim(color, "blue", 20, 40, 2, 100),
        claim(other, "blue", 0, 20, 1, 100),
        claim(where, "shop", 0, 20, 1, 100),
        claim(where, "park", 0, 20, 3, 100),
    ]
    checks = []
    output = []
    with DB(lab / "ledgerprobe", lab / "graph.log") as db:
        store = Graph(db)
        for j, r in enumerate(reports):
            store.add(r, "report-" + str(j))
        for k, t, cut in product(
            [
                sasha,
                full,
                sasha | {"scope": "work"},
                name_key("home", "Lex", "person"),
                color,
                other,
                where,
            ],
            [0, 9, 10, 19, 20, 29, 30, 40],
            [1, 2, 3, 4, 5],
        ):
            v = {"key": k, "atTime": t, "cut": cut}
            hits = store.read(v)
            assert hits == sorted(
                [
                    [r["value"], "report-" + str(i)]
                    for i, r in enumerate(reports)
                    if visible(v, r)
                ]
            )
            values = sorted({x[0] for x in hits})
            answer = resolve(v, reports)
            assert answer == (values[0] if len(values) == 1 else None)
            checks.append({"view": v, "claims": reports})
            if t in (10, 20) and cut <= 4:
                output.append(
                    {
                        **k,
                        "valid": t,
                        "known": cut,
                        "values": " ".join(values),
                        "state": "absent"
                        if not values
                        else "unique"
                        if answer
                        else "disputed",
                    }
                )
    save(out / "graph.csv", output)
    return checks


def sweep(out):
    base = datetime(2026, 1, 15, 12, tzinfo=UTC)
    minute = timedelta(minutes=1)
    checks = []
    rows = []
    for bias, eps in product([0, 10], [0, 2, 5, 10]):
        c = Counter()
        for a, b in product(range(-5, 6), repeat=2):
            ms = [
                {"origin": str(i), "value": x + bias, "radius": 5}
                for i, x in enumerate((a, b))
            ]
            reports = [
                Report(
                    "e",
                    "start",
                    m["origin"],
                    normalize((base + m["value"] * minute).isoformat()),
                    5 * minute,
                    base + 60 * minute,
                )
                for m in ms
            ]
            d = reconcile(reports, eps * minute, base + 61 * minute)
            assert (d.estimate is not None) == permit(eps, ms)
            c["pairs"] += 1
            c["accepted"] += int(d.estimate is not None)
            c["outside_five"] += int(
                d.estimate is not None and abs(d.estimate - base) > 5 * minute
            )
            checks.append({"measurements": ms, "epsilon": eps})
        rows.append({"bias_min": bias, "epsilon_min": eps, **c})
    save(out / "sensitivity.csv", rows)
    return checks


def run(f, prior, lab, out):
    aliases(f, prior, out)
    categorical = graph_cases(lab, out)
    quantitative = sweep(out)
    for a, b, c in product(["", "one", "two"], [1, 2, 5], [0, 1, 2, 7]):
        quantitative.append(
            {
                "measurements": [
                    {"origin": "one", "value": 0, "radius": 2},
                    {"origin": a, "value": b, "radius": c},
                ],
                "epsilon": 3,
            }
        )
    quantitative.extend(
        [
            {"measurements": [], "epsilon": 0},
            {
                "measurements": [
                    {"origin": str(i), "value": 4 * i, "radius": 6} for i in range(3)
                ],
                "epsilon": 5,
            },
        ]
    )
    tests = [x | {"measurements": [], "epsilon": 0} for x in categorical]
    tests.extend(
        {"view": categorical[0]["view"], "claims": [], **x} for x in quantitative
    )
    expected = [
        [resolve(x["view"], x["claims"]), permit(x["epsilon"], x["measurements"])]
        for x in tests
    ]
    assert proof("ClaimAgreement", tests) == expected
    print(
        "NornicDB categorical",
        len(categorical),
        "quantitative",
        len(quantitative),
        "total Lean",
        len(tests),
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
