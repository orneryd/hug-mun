"""Post-score diagnostic. Reference dates are used only for filtering and analysis."""

import sys
from pathlib import Path

from attach_score import compatible, reference
from clauses import csv_rows
from fact_times import classify, read_claim, verify
from fact_times_graph import run as graph
from fact_times_trial import compile_panel
from measure import save
from resolve_audit import labels


def examples(notes, lab, prior, primary):
    cases = csv_rows(notes / "temporal-fact-times/examples.csv")
    panels = {}
    checks = []
    for item in cases:
        claims = {}
        requests = []
        slots = {}
        for i, k in enumerate("ab", 1):
            c = read_claim(
                item["source_" + k].split(),
                i,
                i,
                int(item["day_" + k]),
                primary=primary,
            )
            if c:
                claims[i] = c
            requests.append(classify(item["ask_" + k], primary=primary))
            j = 3 - i if item["ask_a"].startswith("updated ") else i
            slots[k] = str(j)
            slots[k + "_slot"] = str(2 * j)
            slots[k + "_usable"] = "0"
        name = item["case"]
        panel, _, req = compile_panel(name, slots, claims, requests, True, 2, {})
        panels[name] = panel
        checks.append(req)
    verify(checks)
    path = lab / "examples"
    path.mkdir()
    values = graph(prior / "prior/prior", path, panels, checks)
    rows = []
    for case, result in zip(cases, values, strict=True):
        wanted = case["expected"]
        actual = "" if result is None else str(result)
        outcome = "pass" if actual == wanted else "missed" if actual == "" else "wrong"
        rows.append(
            {
                "case": case["case"],
                "expected": wanted,
                "actual": actual,
                "outcome": outcome,
            }
        )
    save(lab / "output/examples.csv", rows)


def inspect(s, lab, prior):
    targets = {
        n: (g, reference(q)) for n, q, _, g in labels(s / "beam-full-2026-12-17") if g
    }
    dates = {
        int(r["slot"]): [int(r[k]) for k in ("year", "month", "day")]
        for r in csv_rows(prior / "prior/follow/dates.csv")
    }
    by_name = {
        r["name"]: r
        for r in csv_rows(lab / "output/predictions.csv")
        if r["arm"] == "versions"
    }
    rows = []
    for old in csv_rows(prior / "output/plain.csv"):
        name = old["name"]
        if name not in targets:
            continue
        groups, points = targets[name]
        if not all(
            int(old[k]) in g and compatible(dates.get(int(old[k + "_slot"])), point)
            for k, g, point in zip("ab", groups, points, strict=True)
        ):
            continue
        p = by_name[name]
        rows.append(
            {
                "name": name,
                "both_years": int(all(dates[int(old[k + "_slot"])][0] for k in "ab")),
                "single_gap": int(p["scalar"]),
                "both_roles": int(all(p[k + "_ask"] != "UNKNOWN" for k in "ab")),
                "both_supported": int(all(p[k + "_support"] == "1" for k in "ab")),
                "both_ready": int(all(p[k + "_ready"] == "1" for k in "ab")),
                "issued": int(bool(p["days"])),
            }
        )
    assert len(rows) == 29
    save(lab / "output/pairs.csv", rows)


if __name__ == "__main__":
    s, notes, lab, prior = map(Path, sys.argv[1:5])
    examples(notes, lab, prior, sys.argv[5:] == ["--primary"])
    inspect(s, lab, prior)
