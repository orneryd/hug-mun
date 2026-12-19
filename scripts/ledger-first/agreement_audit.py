"""Scoring sidecar only. Neither reference IDs nor dates can enter retrieval."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from attach_score import gap, reference
from clauses import csv_rows
from field_retain import mentions
from hint_duration import days
from measure import group_sources, save, sha
from reader import load
from resolve_audit import labels


def support(target, turns, group):
    if not group:
        return "mapping"
    if not target:
        return "unresolved"
    y, m, d = target
    years = {
        yr
        for t in group
        for _, _, mo, day, yr in mentions(turns[t - 1]["content"])
        if (mo, day) == (m, d)
    }
    if y and y in years:
        return "full"
    if years and (not y or 0 in years):
        return "partial"
    return "unresolved"


def layer(status):
    if "mapping" in status:
        return "unmapped"
    if "unresolved" in status:
        return "needs_review"
    return "partial_year" if "partial" in status else "full_dates"


def audit(b, corrected, hn, hints, out):
    assert sha(hints / "selected.json") == next(
        x["sha256"]
        for x in csv_rows(hn / "manifest.csv")
        if x["file"] == "selected.json"
    )
    selected = {r["name"]: r for r in load(hints / "selected.json")}
    positions = {(r["name"], r["side"]): r for r in csv_rows(hn / "positions.csv")}
    rows = []
    deliberate = []
    challenges = []
    seen = set()
    for name, q, turns, targets in labels(b):
        scope, i = name.rsplit("-", 1)
        rub = load(b / "data" / scope / "rubrics.json")
        revised = load(corrected / scope / "rubrics.json")
        if scope not in seen:
            seen.add(scope)
            for j, c in enumerate(rub["contradiction_resolution"], 1):
                groups = group_sources(c, turns)
                clean = len(groups) == 2 and all(
                    g and all(len(options) == 1 for options in g) for g in groups
                )
                ids = [" ".join(o[0][1:] for o in g) for g in groups] if clean else []
                deliberate.append(
                    {
                        "name": f"{scope}-{j}",
                        "kind": c.get("contradiction_type", "unknown"),
                        "mapping": int(clean),
                        "first": ids[0] if clean else "",
                        "second": ids[1] if clean else "",
                    }
                )
        assert q == rub["temporal_reasoning"][int(i) - 1]
        later = revised["temporal_reasoning"][int(i) - 1]
        assert all(
            q[k] == later[k] for k in ("time_points", "question", "source_chat_ids")
        )
        dates = reference(q)
        status = [
            support(d, turns, g)
            for d, g in zip(dates, targets or [None, None], strict=True)
        ]
        tier = layer(status)
        delta = gap(*dates)
        value = abs(delta) if delta is not None else None
        before, after = [days(r["rubric"][0]) for r in (q, later)]
        is_duration = q.get("temporal_type") == "duration_calculation"
        eligible = tier == "full_dates" and is_duration and before is not None
        item = {
            "name": name,
            "a": status[0],
            "b": status[1],
            "tier": tier,
            "duration": int(is_duration),
            "poc": int(eligible),
            "elapsed": value,
            "original": before,
            "corrected": after,
        }
        for k, v in (("original", before), ("corrected", after)):
            item[k + "_mismatch"] = (
                int(value != v)
                if value is not None and v is not None and is_duration
                else ""
            )
        if item["original_mismatch"] == 1 or item["corrected_mismatch"] == 1:
            challenges.append(
                (
                    name,
                    q["question"],
                    q["time_points"],
                    q.get("calculation_required"),
                    q["rubric"],
                    status,
                    [[turns[t - 1]["content"] for t in g] for g in (targets or [])],
                )
            )
        for arm in ("plain", "prior", "constrained"):
            a, z = selected[name][arm]
            dist = gap(a["date"], z["date"])
            item[arm + "_elapsed"] = abs(dist) if dist is not None else ""
            item[arm + "_hits"] = (
                sum(int(positions[name, j][arm + "_hit"]) for j in "AB")
                if targets
                else ""
            )
        rows.append(item)
    assert len(rows) == 200 and len(seen) == 100
    (out.parent / "review.txt").write_text("\n".join(map(str, challenges)))
    save(out / "panel.csv", rows)
    save(out / "contradictions.csv", deliberate)
    save(
        out / "types.csv",
        [
            {"type": k, "questions": v}
            for k, v in sorted(Counter(x["kind"] for x in deliberate).items())
        ],
    )
    groups = defaultdict(list)
    for x in rows:
        groups[x["tier"]].append(x)
        if x["poc"]:
            groups["poc_subset"].append(x)
        groups["all"].append(x)
    summary = []
    for k, items in sorted(groups.items()):
        count = Counter()
        for x in items:
            count["questions"] += 1
            count["mapped"] += int(x["tier"] != "unmapped")
            count["testable"] += int(x["original_mismatch"] != "")
            count["original_flags"] += int(x["original_mismatch"] == 1)
            count["corrected_flags"] += int(x["corrected_mismatch"] == 1)
            for arm in ("plain", "prior", "constrained"):
                hits = x[arm + "_hits"]
                count[arm + "_first"] += hits or 0
                count[arm + "_both"] += int(hits == 2)
                elapsed = x[arm + "_elapsed"]
                count[arm + "_computed"] += int(
                    elapsed != "" and x["original_mismatch"] != ""
                )
                for version in ("original", "corrected"):
                    count[arm + "_" + version] += int(
                        x[version + "_mismatch"] != "" and elapsed == x[version]
                    )
        summary.append({"tier": k, **count})
    save(out / "tiers.csv", summary)
    print(
        "deliberate",
        len(deliberate),
        "strictly mapped",
        sum(x["mapping"] for x in deliberate),
    )


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
