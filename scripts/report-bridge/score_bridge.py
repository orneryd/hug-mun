"""Score only committed layouts. Attribute candidate discovery and evidence losses."""

import sys
from collections import Counter
from pathlib import Path
from statistics import mean

from clauses import csv_rows
from identity_slots_dates import verify
from intact_score import paired
from measure import save
from score_space import grade

from deliver import ARMS
from dispatch import score


def packet_metrics(out, aligned, methods, fields):
    rows = csv_rows(out / "ordering.csv")
    costs = csv_rows(out / "paths.csv")
    evidence = csv_rows(out / "evidence.csv")
    totals = []
    intervals = []

    def values(m):
        return {
            r["name"]: int(r["strict"]) / int(r["targets"])
            for r in rows
            if r["method"] == m
        }

    def presence(m):
        return {
            r["name"]: (int(r["present"]), int(r["full"]))
            for r in evidence
            if r["method"] == m
        }

    old = presence("source")
    bylen = []
    for m in (*methods, "source"):
        base = values(m)
        after = values("Pair")
        assert len(base) == 200 and base.keys() == after.keys()
        intervals.append(
            {
                "control": m,
                "before": mean(base.values()),
                "after": mean(after.values()),
                **paired({k: (v, after[k]) for k, v in base.items()}),
            }
        )
        for length in ("100K", "500K", "1M", "10M"):
            group = [
                r
                for r in rows
                if r["method"] == m and r["name"].startswith(length + "-")
            ]
            bylen.append(
                {
                    "length": length,
                    "method": m,
                    "n": len(group),
                    "hits": sum(int(r["strict"]) for r in group),
                    "targets": sum(int(r["targets"]) for r in group),
                }
            )
        if m == "source":
            continue
        new = presence(m)
        assert old.keys() == new.keys() and len(old) == 2000
        if m != "exchange":
            assert all(new[k][0] >= old[k][0] and new[k][1] >= old[k][1] for k in old)
        totals.append(
            {
                "method": m,
                **{f: sum(int(r[m + "_" + f]) for r in costs) for f in fields},
                "changed": sum(int(r[m + "_used"]) > 0 for r in costs),
                "maximum": max(int(r[m + "_chars"]) for r in costs),
                "extra_cited": sum(max(0, new[k][0] - old[k][0]) for k in old),
                "lost_cited": sum(max(0, old[k][0] - new[k][0]) for k in old),
                "new_support": sum(
                    len(aligned[k, m] - aligned[k, "source"]) for k in base
                ),
                "lost_support": sum(
                    len(aligned[k, "source"] - aligned[k, m]) for k in base
                ),
            }
        )
    save(out / "allocation.csv", totals)
    save(out / "by-length.csv", bylen)
    save(out / "paired-order.csv", intervals)
    return after


def compare(out, aligned, methods, fields):
    after = packet_metrics(out, aligned, methods, fields)
    found = csv_rows(out / "runs.csv")
    counts = []
    for name in ("single", "multi"):
        for subset, part in (
            ("all", found),
            ("ordering", [r for r in found if r["name"] in after]),
        ):
            counts.append(
                {
                    "method": name,
                    "subset": subset,
                    "questions": len(part),
                    "outside": sum(int(r["unseen"]) > 0 for r in part),
                    "searched": sum(int(r[name + "_offered"]) > 0 for r in part),
                    "different": sum(int(r["different"]) for r in part),
                    **{
                        f: sum(int(r[name + "_" + f]) for r in part)
                        for f in ("offered", "guided", "flat", "one", "both", "changed")
                    },
                }
            )
    save(out / "search.csv", counts)


def run(s, notes, base, out):
    verify(notes, out, "winners.csv", "report-bridge")
    score(notes, out)
    grade(
        s,
        notes,
        base,
        out,
        "report-bridge",
        ("linked", "source", *ARMS),
        {"linked": "linked", "source": "append"},
        "action-index",
        ("used", "removed", "freed", "lost"),
        report=compare,
    )
    coverage(out)


def coverage(out, methods=ARMS):
    rows = csv_rows(out / "suite.csv")
    aggregate = []
    for v in ("original", "corrected"):
        for m in ("source", *methods):
            counts = Counter()
            combined = None
            for r in rows:
                if r["version"] == v and r["method"] == m:
                    fields = {
                        k: int(r[k]) for k in ("all", "valid", "complete", "whole")
                    }
                    if r["category"] == "combined":
                        assert combined is None
                        combined = fields
                    else:
                        counts.update(fields)
            assert counts["all"] == 2000 and counts == combined
            aggregate.append({"version": v, "method": m, **counts})
    save(out / "coverage.csv", aggregate)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
