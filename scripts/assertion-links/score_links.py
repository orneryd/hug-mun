"""Post-seal audit. The original strict item matcher sees separate assertions."""

import sys
from pathlib import Path
from statistics import mean

from clauses import csv_rows
from depth import DEPTH
from identity_slots_dates import verify
from intact_score import paired
from inventory_score import measure_packets
from measure import save, sha
from prewrite_score import unpack
from repeated_content import Content
from retrieve import ARMS
from role_match_score import rotated_references
from sequence_score import chronology


def score(s, notes, previous, out):
    depth = out.name == "depth"
    arms = DEPTH if depth else ARMS
    verify(
        notes, out, "seal.csv", "assertion-links/depth" if depth else "assertion-links"
    )
    verify(notes, out.parent if depth else out, "input-seal.csv", "assertion-links")
    base = s / "event-spans-v1"
    packets = s / "selective-open-v1/trial"
    assert (
        sha(previous / "evidence.csv")
        == "b7f194ed22c100b5fdfb0461e1cd1005e2a4b838e87e0b7a3ce39f377c4daf17"
    )

    def old(path):
        return {r["name"]: r for r in csv_rows(path) if r["method"] == "linked"}

    seq = {}

    def observe(name, m, view, groups, ref):
        seq[name, m] = chronology(groups, ref, view)[0]

    measure_packets(
        s,
        base,
        packets,
        out,
        Content(s, base, packets),
        rotated_references(s),
        arms,
        old(notes / "event-budget/ordering.csv"),
        old(previous / "evidence.csv"),
        "linked",
        ("linked",),
        () if depth else (("Neighbor", "Pair"), ("Flat", "Pair"), ("Shuffle", "Pair")),
        inspect=observe,
        unpack_page=unpack,
    )
    assert len(seq) == 200 * len(arms)
    rows = [
        {**r, "chronological": seq[r["name"], r["method"]]}
        for r in csv_rows(out / "ordering.csv")
    ]
    save(out / "items.csv", rows)
    scorecards(out, rows, arms)


def scorecards(out, items, arms):
    sizes = list(csv_rows(out / "costs.csv"))
    evidence = list(csv_rows(out / "evidence.csv"))
    results = []
    changes = []
    indicators = {}
    for m in arms:
        cases = [r for r in items if r["method"] == m]
        costs = [r for r in sizes if r["method"] == m]
        valid = [r for r in evidence if r["method"] == m and r["status"] == "valid"]
        assert (len(cases), len(costs), len(valid)) == (200, 221, 1444)
        scores = {
            field: {r["name"]: int(r[field]) / int(r["targets"]) for r in cases}
            for field in ("strict", "chronological")
        }
        scores["sources"] = {r["name"]: int(r["present"] == r["refs"]) for r in valid}
        scores["whole"] = {r["name"]: int(r["full"] == r["refs"]) for r in valid}
        indicators[m] = scores
        results.append(
            {
                "method": m,
                "questions": len(cases),
                "items": sum(int(r["targets"]) for r in cases),
                **{
                    field: sum(int(r[field]) for r in cases)
                    for field in ("strict", "chronological", "rotated")
                },
                "complete": sum(r["strict"] == r["targets"] for r in cases),
                "mean": mean(scores["strict"].values()),
                "all_sources": sum(scores["sources"].values()),
                "intact": sum(scores["whole"].values()),
                "mean_chars": mean(int(r["chars"]) for r in costs),
                "max_chars": max(int(r["chars"]) for r in costs),
                "pairs_used": sum(int(r["applied"]) for r in costs),
                "reports_lost": sum(int(r["lost"]) for r in costs),
            }
        )
    for before, after in [("linked", m) for m in arms[1:]] + [
        (m, "Pair") for m in arms[2:] if m != "Pair"
    ]:
        for key, scores in indicators[before].items():
            changes.append(
                dict(
                    before=before,
                    after=after,
                    metric=key,
                    **paired(
                        {i: (v, indicators[after][key][i]) for i, v in scores.items()}
                    ),
                )
            )
    save(out / "summary.csv", results)
    save(out / "paired.csv", changes)
    if arms == DEPTH:
        return
    paths = list(csv_rows(out / "paths.csv"))
    save(
        out / "traversal.csv",
        [
            {
                "routed": len(paths),
                "no_offers": sum(r["groups"] == "0" for r in paths),
                **{k: sum(int(r[k]) for r in paths) for k in paths[0] if k != "name"},
            }
        ],
    )


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
