"""Check all controls and compare sealed layouts under both rubric views."""

import sys
from pathlib import Path

from clauses import csv_rows
from grade_blend import compare
from identity_slots_dates import verify
from intact_score import paired
from measure import save
from score_bridge import coverage
from score_space import grade

from layout import ARMS, CONTROLS
from legend import inspect


def run(s, notes, budget, out):
    study = "timeline-space"
    verify(notes, out, "seal.csv", study)
    grade(
        s,
        notes,
        budget,
        out,
        study,
        (*CONTROLS, *ARMS),
        {k: k for k in CONTROLS},
        "chain-gaps",
        ("tokens", "bins", "added", "linked"),
        report=compare,
        unpack_view=inspect,
    )
    coverage(out, ("prior", "direct", *ARMS))
    paths = csv_rows(out / "paths.csv")
    evidence = csv_rows(out / "evidence.csv")
    subset = {r["name"] for r in evidence if r["category"] == "event_ordering"}
    assert len(subset) == 200
    data = []
    for scope, rows in (
        ("all", paths),
        ("ordering", [r for r in paths if r["name"] in subset]),
    ):
        for channel in ("hybrid", "blend"):
            data.append(
                {
                    "scope": scope,
                    "pool": channel,
                    "n": len(rows),
                    "empty": sum(r[channel + "_links"] == "0" for r in rows),
                    **{
                        k: sum(int(r[channel + "_" + k]) for r in rows)
                        for k in (
                            "links",
                            "guided",
                            "different",
                            "new",
                            "topic",
                            "nearby",
                        )
                    },
                }
            )
    save(out / "routes.csv", data)
    counts = []
    for m in ARMS:
        assert all(
            int(r[m + "_tokens"]) <= int(r["ceiling"]) and int(r[m + "_chars"]) <= 32000
            for r in paths
        )
        counts.append(
            {
                "method": m,
                "changed": sum(r[m + "_added"] != "0" for r in paths),
                "different_from_guided": sum(r["vs_" + m] == "1" for r in paths)
                if m != "Pair"
                else 0,
                "savings": sum(
                    int(r["ceiling"]) - int(r[m + "_tokens"]) for r in paths
                ),
                "tokens_max": max(int(r[m + "_tokens"]) for r in paths),
            }
        )
    save(out / "costs.csv", counts)
    valid = {(r["method"], r["name"]): r for r in evidence if r["status"] == "valid"}
    names = sorted({n for _, n in valid})
    assert len(names) == 1444
    changes = []
    for a, b in [("prior", m) for m in ARMS] + [(m, "Pair") for m in ARMS[:-1]]:
        for field in ("present", "full"):
            for total in (False, True):

                def val(m, n, total=total, field=field):
                    r = valid[m, n]
                    return int(r[field] == r["refs"]) if total else int(r[field])

                pairs = {n: (val(a, n), val(b, n)) for n in names}
                if a == "prior":
                    assert all(x <= y for x, y in pairs.values())
                changes.append(
                    {
                        "before": a,
                        "after": b,
                        "measure": field,
                        "complete": int(total),
                        **paired(pairs),
                    }
                )
    save(out / "comparisons.csv", changes)
    prev = {r["method"]: r for r in csv_rows(out / "ordering-summary.csv")}
    for k in ("strict", "chronological", "complete_chronological"):
        for m in ARMS:
            assert int(prev[m][k]) >= int(prev["prior"][k])
    bound = csv_rows(out / "bound-detail.csv")
    checks = []
    for version in ("original", "corrected"):
        reduced = {
            (r["method"], r["name"]): r for r in bound if r["version"] == version
        }
        for m in ARMS:
            for metric in ("found", "near", "clear"):
                differences = [
                    int(reduced[m, n][metric]) - int(r[metric])
                    for (arm, n), r in reduced.items()
                    if arm == "prior"
                ]
                checks.append(
                    {
                        "version": version,
                        "method": m,
                        "metric": metric,
                        "cases": len(differences),
                        "gains": sum(max(0, d) for d in differences),
                        "losses": sum(max(0, -d) for d in differences),
                    }
                )
    save(out / "changes-values.csv", checks)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
