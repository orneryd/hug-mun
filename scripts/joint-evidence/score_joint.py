"""Reproduce strict metrics. Keep lexical pooling separate from retrieval."""

import sys
from pathlib import Path

from clauses import csv_rows
from intact_score import paired
from joint_assignment_citations import measure
from measure import save
from reader import load
from repeat import unpack
from role_match_score import records, rotated_references
from score_bridge import coverage, packet_metrics
from score_space import grade
from timeline_axes import keywords


def report(out, aligned, methods, fields):
    order = packet_metrics(out, aligned, methods, fields)
    old = {
        r["name"]: int(r["strict"]) / int(r["targets"])
        for r in csv_rows(out / "ordering.csv")
        if r["method"] == "previous"
    }
    assert old.keys() == order.keys()
    save(out / "comparison.csv", [paired({k: (v, order[k]) for k, v in old.items()})])
    rows = csv_rows(out / "paths.csv")
    search = []
    for subset in ("all", "ordering"):
        part = [r for r in rows if subset == "all" or r["name"] in order]
        search.append(
            dict(
                subset=subset,
                n=len(part),
                eligible=sum(int(r["offers"]) > 0 for r in part),
                **{
                    k: sum(int(r[k]) for r in part)
                    for k in ("offers", "joint", "flat", "changed_first")
                },
            )
        )
    save(out / "search.csv", search)


def pooled(raw, gap, balanced=False):
    lookup = {}
    for k, rows in raw.items():
        pairs = [
            v | rows[j + gap]
            for j, v in rows.items()
            if gap
            and j + gap in rows
            and (not balanced or (j + 1 in rows and j + 2 in rows))
        ]
        lookup[k] = list(rows.values()) + pairs
    return lookup


def diagnose(s, out):
    rotated = rotated_references(s)
    rows = []
    last = None
    for name, _, n, _, _, bank, _, groups, ref in records(
        s, s / "event-spans-v1", s / "selective-open-v1/trial"
    ):
        if n != 192 or groups is None:
            continue
        scope = name.rsplit("-", 1)[0]
        if scope != last:
            pages = load(out / "pack" / (scope + ".json"))
            last = scope
        cited = {k for g in groups for opt in g for k in opt}
        available = {
            k: {j: keywords(x[2]) for j, x in enumerate(bank[k])} for k in cited
        }
        for m in ("previous", "Pair", "all_cited"):
            raw = available
            if m != "all_cited":
                raw = {}
                for k, j, a, b in pages[name][m]["rows"]:
                    if k in cited:
                        raw.setdefault(k, {})[j] = keywords(bank[k][j][2][a:b])
            for gap in (0, 1, 2, "near", "far"):
                lookup = pooled(
                    raw, {"near": 1, "far": 2}.get(gap, gap), isinstance(gap, str)
                )
                matched = measure(groups, ref, lookup, True)[1]
                rows.append(
                    {
                        "name": name,
                        "method": m,
                        "gap": gap,
                        "targets": len(ref),
                        "matched": matched,
                        "complete": int(matched == len(ref)),
                        "unrelated": measure(groups, rotated[name], lookup, True)[1],
                        "rotated": len(rotated[name]),
                        "unions": sum(len(v) - len(raw[k]) for k, v in lookup.items()),
                    }
                )
    save(out / "pool-detail.csv", rows)
    result = []
    for m in ("previous", "Pair", "all_cited"):
        for gap in (0, 1, 2):
            part = [r for r in rows if r["gap"] == gap and r["method"] == m]
            assert len(part) == 200
            result.append(
                dict(
                    method=m,
                    gap=gap,
                    **{
                        k: sum(r[k] for r in part)
                        for k in (
                            "targets",
                            "matched",
                            "complete",
                            "unrelated",
                            "rotated",
                            "unions",
                        )
                    },
                )
            )
    save(out / "pool.csv", result)
    balanced = []
    for m in ("previous", "Pair", "all_cited"):

        def take(gap, m=m):
            return {r["name"]: r for r in rows if r["method"] == m and r["gap"] == gap}

        near, far = take("near"), take("far")
        assert (
            len(near) == 200
            and near.keys() == far.keys()
            and all(near[k]["unions"] == far[k]["unions"] for k in near)
        )
        balanced.append(
            dict(
                method=m,
                unions=sum(r["unions"] for r in near.values()),
                near=sum(r["matched"] for r in near.values()),
                far=sum(r["matched"] for r in far.values()),
                near_rotated=sum(r["unrelated"] for r in near.values()),
                far_rotated=sum(r["unrelated"] for r in far.values()),
                **paired(
                    {
                        k: (
                            far[k]["matched"] / r["targets"],
                            r["matched"] / r["targets"],
                        )
                        for k, r in near.items()
                    }
                ),
            )
        )
    save(out / "balanced.csv", balanced)


def run(s, notes, base, out):
    controls = {"linked": "linked", "source": "source", "previous": "Pair"}
    grade(
        s,
        notes,
        base,
        out,
        "joint-evidence",
        (*controls, "missing", "flat", "Pair"),
        controls,
        "revision-groups",
        ("used", "added", "restored"),
        report=report,
        unpack_view=unpack,
    )
    coverage(out, ("previous", "missing", "flat", "Pair"))
    diagnose(s, out)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
