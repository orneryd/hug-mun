"""Compare sealed parent-turn search with single-span retrieval."""

import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from clauses import csv_rows
from identity_slots_dates import verify
from layout_audit import compare, losses
from layout_parent import ARMS
from layout_reader import STUDY
from measure import save
from reader import load
from role_match_score import records, report_scores, rotated_references
from selective_open_witness import controls, witnesses


def score(s, notes, base, packets, out):
    verify(notes, out, "parent-lock.csv", STUDY)
    with TemporaryDirectory(dir=out) as folder:
        report_scores(notes, Path(folder), out.resolve() / "parent-reports.csv", ARMS)
        (Path(folder) / "reports.csv").replace(out / "parent-score.csv")
    grouped = load(out / "parent.json")
    _, bits = controls(notes, packets)
    rotated = rotated_references(s)
    expected = {
        (r["name"], int(r["limit"])): r
        for r in csv_rows(out / "ordering.csv")
        if r["method"] in ("first", "three")
    }
    previous = {(r["name"], r["item"]): r for r in csv_rows(out / "loss.csv")}
    details = []
    rows = []
    seen = 0
    for name, cat, n, _, _, bank, _, groups, ref in records(s, base, packets):
        if n != 384:
            continue
        seen += 1
        choices = grouped.pop(name, None)
        if cat != "event_ordering":
            continue
        assert choices
        for method in ARMS:
            opts = choices[method]
            for r in witnesses(bank, opts, groups, ref, rotated[name], bits[name]):
                if method == "span":
                    old = expected.pop((name, r["limit"]))
                    assert all(int(old[k]) == v for k, v in r.items())
                rows.append({"name": name, "method": method, **r})
            for r in losses(
                name, bank, groups, ref, bits[name], opts, [row[:1] for row in opts]
            ):
                before = previous[name, str(r["item"])]
                details.append(
                    {
                        "method": method,
                        "name": name,
                        "item": r["item"],
                        "stage": before["stage"],
                        "old": int(int(before["viable"]) > 0),
                        "new": int(r["viable"] > 0),
                    }
                )
    assert seen == 2000 and not expected and not grouped
    result = []
    for k in (1, 3):

        def arm(m, limit=k):
            return {
                r["name"]: r for r in rows if r["method"] == m and r["limit"] == limit
            }

        first = arm("span")
        for m in ARMS:
            subset = arm(m)
            assert len(subset) == 200
            hits = sum(r["linked"] for r in subset.values())
            counts = {
                key: sum(r[key] for r in subset.values())
                for key in ("best", "rotated", "assigned")
            }
            diff = compare(
                {
                    name: (
                        first[name]["linked"] / r["targets"],
                        r["linked"] / r["targets"],
                    )
                    for name, r in subset.items()
                }
            )
            result.append({"limit": k, "method": m, "linked": hits, **counts, **diff})
            if k == 3:
                assert sum(r["new"] for r in details if r["method"] == m) == hits
    save(out / "parent-results.csv", result)
    save(out / "parent-choices.csv", rows)
    save(out / "parent-changes.csv", [r for r in details if r["old"] != r["new"]])


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
