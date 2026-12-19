"""Post-freeze analysis. Ordered source groups are a proxy for identifying each event."""

import sys
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path

from attach_score import compatible, reference
from clauses import csv_rows
from competing_audit import interval
from hint_duration import days
from measure import save, sha
from reader import load
from resolve_audit import labels
from stage_rules import METHODS


def dispatch(notes, out):
    keys = {r["id"]: r for r in csv_rows(notes / "temporal-agreement/routes-key.csv")}
    totals = defaultdict(Counter)
    for r in csv_rows(out / "clocks.csv"):
        k = keys[r["report"]]
        if k["origin"] != r["report"]:
            continue
        c = totals[r["clock"], r["cut"]]
        c["reports"] += 1
        if r["answer"]:
            c["correct" if r["answer"] == k["entity"] else "wrong"] += 1
        else:
            c["withheld"] += 1
            c[r["reason"]] += 1
    assert len(totals) == 4 and all(c["reports"] == 18 for c in totals.values())
    fields = [
        "reports",
        "correct",
        "wrong",
        "withheld",
        "ambiguous",
        "conflict",
        "unknown",
    ]
    save(
        out / "dispatch.csv",
        [
            {"clock": a, "cut": b, **{k: c[k] for k in fields}}
            for (a, b), c in totals.items()
        ],
    )


def coverage(target, prior, out, dates):
    pools = defaultdict(list)
    for r in csv_rows(prior / "follow/trace.csv"):
        if int(r["pooled"]):
            pools[r["name"], r["side"]].append((int(r["slot"]), int(r["turn"])))
    edges = {(int(r["a"]), int(r["b"])) for r in csv_rows(out / "edges.csv")}
    audit = []
    for row in csv_rows(out / "pairs.csv"):
        n = row["name"]
        if n not in target:
            continue
        groups, points = target[n]
        sides = [pools[n, k] for k in "ab"]
        assert len(sides[0]) == int(row["left"]) and len(sides[1]) == int(row["right"])
        c = Counter()
        for (a, x), (b, y) in product(*sides):
            if a == b:
                continue
            linked = tuple(sorted((a, b))) in edges
            hit = x in groups[0] and y in groups[1]
            dated = (
                hit
                and compatible(dates[a], points[0])
                and compatible(dates[b], points[1])
            )
            c.update(
                {
                    "distinct": 1,
                    "linked": linked,
                    "hit": hit,
                    "dated": dated,
                    "linked_hit": linked and hit,
                    "linked_dated": linked and dated,
                }
            )
        assert c["linked"] == int(row["linked"])
        audit.append(
            {
                "name": n,
                **{
                    k: c[k]
                    for k in [
                        "distinct",
                        "linked",
                        "hit",
                        "dated",
                        "linked_hit",
                        "linked_dated",
                    ]
                },
            }
        )
    assert len(audit) == 195
    save(out / "audit.csv", audit)
    save(
        out / "coverage.csv",
        [
            {
                "unit": unit,
                **{
                    k: sum(
                        int(r[k] > 0) if unit == "questions" else r[k] for r in audit
                    )
                    for k in audit[0]
                    if k != "name"
                },
            }
            for unit in ("questions", "pairs")
        ],
    )


def run(s, notes, lab, prior):
    out = lab / "output"
    for f in ("frozen.csv", "sensitivity.csv", "control.csv"):
        assert (out / f).read_bytes() == (
            notes / "temporal-stages/results" / f
        ).read_bytes()
        for r in csv_rows(out / f):
            assert sha(out / r["file"]) == r["sha256"]
    for r in csv_rows(notes / "temporal-bindings/contractions/frozen.csv"):
        if r["file"] in ("dates.csv", "trace.csv"):
            assert sha(prior / "follow" / r["file"]) == r["sha256"]
    dispatch(notes, out)
    root = s / "beam-full-2026-12-17"
    target = {n: (g, reference(q)) for n, q, _, g in labels(root) if g}
    dates = {
        int(r["slot"]): [int(r[k]) for k in ("year", "month", "day")]
        for r in csv_rows(prior / "follow/dates.csv")
    }
    coverage(target, prior, out, dates)
    panels = defaultdict(dict)
    calendars = defaultdict(Counter)
    diagnostics = {r["name"]: r for r in csv_rows(out / "pairs.csv")}
    active = defaultdict(Counter)
    prior_rows = {}
    for r in (
        csv_rows(out / "predictions.csv")
        + csv_rows(out / "exploratory.csv")
        + csv_rows(out / "plain.csv")
    ):
        n, a = r["name"], r["arm"]
        if a == "distinct":
            prior_rows[n] = r
        if a in ("linked", "one", "any"):
            active[a]["rewarded_pairs"] += int(
                r.get("rewarded", diagnostics[n]["rewarded"])
            )
            active[a]["questions"] += bool(
                int(r.get("rewarded", diagnostics[n]["rewarded"]))
            )
            active[a]["changed"] += any(
                r[k] != prior_rows[n][k] for k in ("a_slot", "b_slot")
            )
        if n in target:
            groups, points = target[n]
            c = Counter()
            for i, k in enumerate("ab"):
                t = int(r[k])
                slot = int(r[k + "_slot"])
                hit = bool(t and t in groups[i])
                c["hit"] += hit
                c["wrong"] += bool(t and not hit)
                c["opposite"] += bool(t and not hit and t in groups[1 - i])
                c["dated"] += hit and compatible(dates[slot], points[i])
                c["withheld"] += not t
                c["usable"] += int(r[k + "_usable"])
            c["both"] = int(c["hit"] == 2)
            c["both_dated"] = int(c["dated"] == 2)
            c["same_slot"] = int(r["a_slot"] != "0" and r["a_slot"] == r["b_slot"])
            assert n not in panels[a]
            panels[a][n] = c
        scope, num = n.rsplit("-", 1)
        for view, data in (
            ("original", root / "data"),
            ("corrected-v1", prior / "prior/corrected"),
        ):
            rubric = load(data / scope / "rubrics.json")["temporal_reasoning"][
                int(num) - 1
            ]["rubric"][0]
            v = days(rubric)
            c = calendars[a, view]
            c["questions"] += 1
            c["issued"] += bool(r["days"])
            if v is not None:
                c["labels"] += 1
                if r["days"]:
                    c["equal" if int(r["days"]) == v else "wrong"] += 1
                else:
                    c["withheld"] += 1
    assert set(panels) == set(METHODS) | {"one", "any", "plain"} and all(
        len(p) == 195 for p in panels.values()
    )
    assert len(calendars) == 14 and all(
        v["questions"] == 200 and v["labels"] == 121 for v in calendars.values()
    )

    # Keep the previously frozen tables byte-identical. Write the new arm separately.
    def split(f, rows, key="arm"):
        save(out / ("plain_" + f + ".csv"), [r for r in rows if r[key] == "plain"])
        save(out / (f + ".csv"), [r for r in rows if r[key] != "plain"])

    split(
        "summary",
        [
            {
                "arm": a,
                **{
                    k: sum(row[k] for row in rows.values())
                    for k in next(iter(rows.values()))
                },
            }
            for a, rows in panels.items()
        ],
    )
    split(
        "calendar",
        [
            {
                "arm": a,
                "view": v,
                **{
                    k: c[k]
                    for k in (
                        "questions",
                        "issued",
                        "labels",
                        "equal",
                        "wrong",
                        "withheld",
                    )
                },
            }
            for (a, v), c in calendars.items()
        ],
    )
    save(out / "activation.csv", [{"arm": a, **dict(c)} for a, c in active.items()])
    paired = []
    for a, b in [
        ("ties", "stage"),
        ("stage", "distinct"),
        ("ties", "linked"),
        ("distinct", "linked"),
        ("distinct", "one"),
        ("distinct", "any"),
        ("ties", "plain"),
    ]:
        for k in ("both", "both_dated", "wrong"):
            first, second = [
                {n: c[k] / (2 if k == "wrong" else 1) for n, c in panels[arm].items()}
                for arm in (a, b)
            ]
            paired.append(
                {"before": a, "after": b, "metric": k, **interval(first, second)}
            )
    split("paired", paired, "after")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
