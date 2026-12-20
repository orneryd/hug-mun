"""Run after sealing rankings. Attribute paired differences to availability or selection."""

import sys
from pathlib import Path

from clauses import csv_rows
from intact_score import paired
from measure import save


def audit(old, doc, out):
    def table(path):
        rows = csv_rows(path / "pairs.csv")
        assert len(rows) == 180
        return {r["name"]: r for r in rows}

    base = table(old)
    decisions = []
    funnel = []
    for arm in ("primary", "focused", "reserved", "early", "rrf"):
        folder = doc / arm
        rows = table(folder)
        assert rows.keys() == base.keys()
        for k, r in rows.items():
            assert all(
                r[x] == base[k][x]
                for x in ("pool_pair", "Flat_2", "Flat_ordered", "seed_pair", "seed_2")
            )
        for method, link in (("Joint", "link"), ("Recent", "adjacent")):
            for model, ref in (
                ("previous", "Joint_2"),
                ("ordinary", "Flat_2"),
                ("pooled", "Recent_2"),
                ("late", "Joint_2"),
            ):
                src = (
                    rows
                    if model == "pooled"
                    else table(doc / "focused")
                    if model == "late"
                    else base
                )
                diff = {
                    k: (int(src[k][ref]), int(r[method + "_2"]))
                    for k, r in rows.items()
                }
                decisions.append(
                    {
                        "graph": arm,
                        "method": method,
                        "comparison": model,
                        "before": sum(x for x, y in diff.values()),
                        "after": sum(y for x, y in diff.values()),
                        **paired(diff),
                    }
                )
            groups = {"unavailable": [], "unlinked": [], "lost_rank": [], "success": []}
            for k, r in rows.items():
                b = base[k]
                g = (
                    "unavailable"
                    if b["pool_pair"] == "0"
                    else "unlinked"
                    if b["link"] == "0"
                    else "lost_rank"
                    if b["Joint_2"] == "0"
                    else "success"
                )
                groups[g].append(r)
            for g, subset in groups.items():
                funnel.append(
                    {
                        "graph": arm,
                        "method": method,
                        "was": g,
                        "cases": len(subset),
                        "linked": sum(int(r[link]) for r in subset),
                        "selected": sum(int(r[method + "_2"]) for r in subset),
                        "via_fallback": sum(
                            int(r[method + "_2"])
                            for r in subset
                            if r[method + "_path"] == "0"
                        ),
                    }
                )
    save(out / "paired.csv", decisions)
    save(out / "funnel.csv", funnel)


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
