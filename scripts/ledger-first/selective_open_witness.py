"""Score pooled and same-line witnesses separately. Reference words are evaluator-only."""

from collections import defaultdict

from clauses import csv_rows
from identity_slots_dates import verify
from joint_assignment import greedy
from joint_assignment_citations import measure
from joint_assignment_pairs import STUDY as PREVIOUS
from measure import save
from reader import load
from selective_open import METHODS, STUDY
from timeline_axes import keywords
from timeline_axes_search import LIMITS


def controls(notes, out):
    verify(notes, out, "selection-seal.csv", STUDY)
    choices = load(out / "picks.json")
    matrices = {
        r["name"]: r["bits"][1:]
        for r in csv_rows(notes / PREVIOUS / "matrices.csv")
        if r["mode"] == "raw"
    }
    return choices, matrices


def witnesses(material, picks, groups, ref, other, bits):
    assert len(bits) == len(ref) * len(picks)
    n = len(ref)
    pairs = greedy(
        [[j for j in range(n) if bits[i * n + j] == "1"] for i in range(len(picks))]
    )
    for limit in (1, 3):
        pool = defaultdict(list)
        linked = 0
        for i, options in enumerate(picks):
            single = defaultdict(list)
            for t, j in options[:limit]:
                k = "u" + str(t)
                ws = keywords(material[k][j][2])
                pool[k].append(ws)
                single[k].append(ws)
            if i in pairs and len(groups) == n:
                j = pairs[i]
                linked += measure([groups[j]], [ref[j]], single, False)[1]
        yield {
            "limit": limit,
            "lines": len(picks),
            "assigned": sum(bool(row) for row in picks),
            "targets": n,
            "best": measure(groups, ref, pool, False)[1],
            "rotated": measure(groups, other, pool, False)[1],
            "other": len(other),
            "paired": len(pairs),
            "eligible": n if len(groups) == n else 0,
            "linked": linked,
        }


def summary(rows, out, paired):
    assert len(rows) == 3200
    totals = []
    comparisons = []
    for n in LIMITS:
        for limit in (1, 3):
            group = [r for r in rows if r["width"] == n and r["limit"] == limit]
            for method in METHODS:
                sub = [r for r in group if r["method"] == method]
                assert len(sub) == 200 and sum(r["paired"] for r in sub) == 621
                totals.append(
                    dict(
                        width=n,
                        limit=limit,
                        method=method,
                        **{
                            k: sum(r[k] for r in sub)
                            for k in (
                                "lines",
                                "assigned",
                                "best",
                                "targets",
                                "rotated",
                                "other",
                                "eligible",
                                "linked",
                            )
                        },
                        aligned_matched=sum(r["paired"] for r in sub if r["eligible"]),
                    )
                )
            for num, den in (
                ("best", "targets"),
                ("linked", "eligible"),
                ("rotated", "other"),
            ):
                comparisons.append(
                    dict(
                        width=n,
                        limit=limit,
                        **paired(group, "clip", "uncertain", num, den),
                    )
                )
    save(out / "witnesses.csv", rows)
    save(out / "selected.csv", totals)
    save(out / "selection-paired.csv", comparisons)
