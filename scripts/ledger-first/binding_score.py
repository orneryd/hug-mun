"""Evaluate frozen choices and count which independent checks lose dated sources."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from attach_score import compatible, reference
from binding_rules import ARMS
from clauses import csv_rows
from competing_audit import interval
from hint_duration import days
from measure import save, sha
from reader import load
from resolve_audit import labels


def dispatch(notes, out):
    keys = {r["id"]: r for r in csv_rows(notes / "temporal-agreement/routes-key.csv")}
    totals = defaultdict(Counter)
    for r in csv_rows(out / "vehicles.csv"):
        k = keys[r["report"]]
        assert (k["origin"] != r["report"]) == (r["role"] == "relay")
        if r["role"] == "relay":
            continue
        c = totals[r["arm"], r["cut"]]
        c["reports"] += 1
        c[r["role"] + "_role"] += 1
        if r["answer"]:
            c["correct" if r["answer"] == k["entity"] else "wrong"] += 1
        else:
            c["abstain"] += 1
            c[r["reason"]] += 1
    assert len(totals) == 4 and all(c["reports"] == 18 for c in totals.values())
    fields = [
        "reports",
        "witness_role",
        "mover_role",
        "correct",
        "wrong",
        "abstain",
        "ambiguous",
        "unknown",
        "conflict",
        "mismatch",
        "unsupported",
    ]
    save(
        out / "dispatch.csv",
        [
            {"arm": arm, "cut": cut, **{k: c[k] for k in fields}}
            for (arm, cut), c in totals.items()
        ],
    )


def run(s, notes, lab, prior):
    out = lab / "output"
    assert (out / "frozen.csv").read_bytes() == (
        notes / "temporal-bindings/results/frozen.csv"
    ).read_bytes()
    for r in csv_rows(out / "frozen.csv"):
        assert (
            sha((lab if r["file"] in ("trace.csv", "dates.csv") else out) / r["file"])
            == r["sha256"]
        )
    dispatch(notes, out)
    b = s / "beam-full-2026-12-17"
    target = {n: (g, reference(q)) for n, q, _, g in labels(b) if g}
    assert len(target) == 195
    dates = {
        r["slot"]: [int(r[k]) for k in ("year", "month", "day")]
        for r in csv_rows(lab / "dates.csv")
    }
    trace = defaultdict(list)
    for t in csv_rows(lab / "trace.csv"):
        trace[t["name"], t["side"]].append(t)
    gates = ["actor", "role", "action", "object", "time", "order"]
    audit = []
    for name, (groups, points) in target.items():
        for side, g, point in zip("ab", groups, points, strict=True):
            pool = trace[name, side]
            source = [x for x in pool if int(x["turn"]) in g]
            dated = [x for x in source if compatible(dates[x["slot"]], point)]
            candidates = [x for x in dated if int(x["pooled"])]
            good = [x for x in candidates if all(int(x[k]) for k in gates)]
            audit.append(
                {
                    "name": name,
                    "side": side,
                    "source": int(bool(source)),
                    "date": int(bool(dated)),
                    "pooled": int(bool(candidates)),
                    **{k: int(any(int(x[k]) for x in candidates)) for k in gates},
                    "all": int(bool(good)),
                    "safe": int(any(int(x["safe"]) for x in good)),
                    "full": int(
                        any(int(x["safe"]) and dates[x["slot"]][0] for x in good)
                    ),
                }
            )
    save(out / "audit.csv", sorted(audit, key=lambda r: (r["name"], r["side"])))
    save(
        out / "coverage.csv",
        [{k: sum(r[k] for r in audit) for k in audit[0] if k not in ("name", "side")}],
    )
    panels = defaultdict(dict)
    calendar = defaultdict(Counter)
    predictions = csv_rows(out / "predictions.csv")
    previous = csv_rows(prior / "output/predictions.csv")
    for row in predictions + previous:
        name, arm = row["name"], row["arm"]
        metrics = Counter()
        if name in target:
            groups, points = target[name]
            for i, side in enumerate("ab"):
                t = int(row[side])
                hit = bool(t and t in groups[i])
                metrics["selected"] += bool(t)
                metrics["hit"] += hit
                metrics["wrong"] += bool(t and not hit)
                metrics["opposite"] += bool(t and not hit and t in groups[1 - i])
                metrics["abstain"] += not t
                if arm in ARMS:
                    metrics["date_hit"] += bool(
                        hit and compatible(dates[row[side + "_slot"]], points[i])
                    )
                    metrics["usable"] += int(row[side + "_usable"])
            metrics["both"] = int(metrics["hit"] == 2)
            assert name not in panels[arm]
            panels[arm][name] = metrics
        scope, num = name.rsplit("-", 1)
        for view, root in (
            ("original", b / "data"),
            ("corrected-v1", prior / "corrected"),
        ):
            c = calendar[arm, view]
            c["questions"] += 1
            c["all_issued"] += bool(row["days"])
            val = days(
                load(root / scope / "rubrics.json")["temporal_reasoning"][int(num) - 1][
                    "rubric"
                ][0]
            )
            if val is not None:
                c["labels"] += 1
                if row["days"]:
                    c["equal" if int(row["days"]) == val else "wrong"] += 1
                else:
                    c["abstain"] += 1
    assert len(panels) == len(ARMS) + 3 and all(
        len(values) == 195 for values in panels.values()
    )
    assert all(c["questions"] == 200 and c["labels"] == 121 for c in calendar.values())
    fields = ["questions", "all_issued", "labels", "equal", "wrong", "abstain"]
    save(
        out / "calendar.csv",
        [
            {"arm": a, "view": v, **{k: c[k] for k in fields}}
            for (a, v), c in calendar.items()
        ],
    )
    save(
        out / "summary.csv",
        [
            {
                "arm": arm,
                **{
                    k: sum(m[k] for m in rows.values())
                    if k in next(iter(rows.values()))
                    else ""
                    for k in [
                        "selected",
                        "hit",
                        "wrong",
                        "opposite",
                        "abstain",
                        "both",
                        "date_hit",
                        "usable",
                    ]
                },
            }
            for arm, rows in panels.items()
        ],
    )
    paired = []
    for arm in ("pooled", "checked", "compatible"):
        for metric in ("hit", "wrong", "both"):
            a, b1 = [
                {
                    name: r[metric] / (1 if metric == "both" else 2)
                    for name, r in panels[k].items()
                }
                for k in (arm, "strict")
            ]
            paired.append({"base": arm, "metric": metric, **interval(a, b1)})
    save(out / "paired.csv", paired)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
