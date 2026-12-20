"""Evaluation runs only after locking the question-blind index and layouts."""

import sys
from pathlib import Path
from statistics import mean

from assess import check
from clauses import csv_rows
from grade_blend import compare
from grade_gaps import metrics
from identity_slots_dates import verify
from intact_score import paired
from measure import save
from reader import load
from repeat import unpack
from role_match_score import records
from score_bridge import coverage
from score_space import grade

from build import ARMS, CONTROLS


def run(s, notes, budget, out):
    study = "topic-history/exchange" if out.name == "exchange" else "topic-history"
    verify(notes, out, "seal.csv", study)
    paths = csv_rows(out / "paths.csv")
    subset = []
    last = None
    stats = []
    for n, _, width, _, _, bank, _, groups, ref in records(
        s, s / "event-spans-v1", s / "selective-open-v1/trial"
    ):
        if width != 192 or groups is None:
            continue
        scope = n.rsplit("-", 1)[0]
        if last != scope:
            pack = load(out / "pack" / (scope + ".json"))
            last = scope
        subset.append(n)
        cited = {k for g in groups for opt in g for k in opt}
        for m in ("prior", "direct", *ARMS):
            cost, _, view = unpack(bank, pack[n][m])
            assert cost <= 32000
            score = metrics(groups, ref, {k: view[k] for k in cited & view.keys()})
            stats.append(
                {
                    "name": n,
                    "method": m,
                    "n": len(ref),
                    **score,
                    "complete": int(score["order"] == len(ref)),
                }
            )
    save(out / "timelines.csv", stats)
    runs = []
    if out.name == "exchange":
        paths = []
    for label, rows in (
        ("all", paths),
        ("ordering", [r for r in paths if r["name"] in subset]),
    ):
        if not paths:
            break
        runs.append(
            {
                "scope": label,
                "n": len(rows),
                **{
                    k: sum(int(r[k]) for r in rows)
                    for k in ("routed", "pairs", "first", "guided", "different")
                },
                "no_links": sum(
                    r["routed"] == "1" and not int(r["pairs"]) for r in rows
                ),
            }
        )
    if runs:
        save(out / "search.csv", runs)
    contrasts = []
    for metric in ("order", "strict", "complete"):

        def scores(m, metric=metric):
            return {
                r["name"]: r[metric] / (1 if metric == "complete" else r["n"])
                for r in stats
                if r["method"] == m
            }

        for a, b in [
            (m, "Pair") for m in ("prior", "direct", "prose", "roles", "flat")
        ] + [("prior", "prose"), ("prose", "roles")]:
            x, y = scores(a), scores(b)
            assert len(x) == len(y) == 200
            contrasts.append(
                {
                    "metric": metric,
                    "before": a,
                    "after": b,
                    "base": mean(x.values()),
                    "candidate": mean(y.values()),
                    **paired({k: (v, y[k]) for k, v in x.items()}),
                }
            )
    save(out / "comparisons.csv", contrasts)
    grade(
        s,
        notes,
        budget,
        out,
        study,
        (*CONTROLS, *ARMS),
        {k: k for k in CONTROLS},
        "chain-gaps",
        ("reports", "intact", "expanded") if runs else ("added", "removed", "retry"),
        report=compare,
        unpack_view=unpack,
    )
    coverage(out, ("prior", "direct", *ARMS))
    check(out)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
