"""Paired, conversation-clustered comparison after all proposals and decisions are frozen."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from attach_score import compatible, reference
from clauses import csv_rows
from frame_score import interval
from hint_panel import ARMS
from measure import save, sha
from reader import load
from resolve_audit import labels


def run(b, hn, lab):
    out = lab / "output"
    for r in csv_rows(out / "manifest.csv"):
        assert sha(lab / r["file"]) == r["sha256"]
    panel = {r["name"]: r for r in load(lab / "selected.json")}
    assert len(panel) == 200
    details = []
    scores = defaultdict(Counter)
    pairs = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for name, q, _, targets in labels(b):
        r = panel[name]
        if not targets:
            continue
        scope = name.rsplit("-", 1)[0]
        dates = reference(q)
        line = {"name": name}
        for arm in ARMS:
            c = scores[arm]
            outcomes = []
            first = 0
            for j, (x, target, day) in enumerate(
                zip(r[arm], targets, dates, strict=True)
            ):
                chosen = bool(x["uid"])
                hit = x["turn"] in target
                exact = hit and compatible(x["date"], day)
                first += int((x["turn"] or r["hybrid"][j]) in target)
                c["picked"] += int(chosen)
                c["wrong_turn"] += int(chosen and not hit)
                c["source_day"] += int(exact)
                outcomes.append(exact)
                line[arm + "_" + "AB"[j]] = x["uid"]
            line[arm] = int(all(outcomes))
            diff = line[arm] - line["plain"]
            c["mapped"] += 1
            c["first"] += first
            c["both_first"] += int(first == 2)
            c["both_source_day"] += line[arm]
            c["won"] += int(diff > 0)
            c["lost"] += int(diff < 0)
            pairs[arm][scope][0] += diff
            pairs[arm][scope][1] += 1
        details.append(line)
    assert len(details) == 195
    save(out / "pairs.csv", details)
    summary = []
    for arm in ARMS:
        budget = [r for r in csv_rows(out / "budget.csv") if r["arm"] == arm]
        assert sum(int(r["choices"]) for r in budget) == 2628
        lo, hi = interval(pairs[arm])
        summary.append(
            {
                "arm": arm,
                **scores[arm],
                "low_pp": lo,
                "high_pp": hi,
                "hints": sum(int(r["hints"]) for r in budget),
                "peak_chars": max(int(r["chars"]) for r in budget),
                "fallback_packets": sum(int(r["overflow"]) for r in budget),
            }
        )
    save(out / "scores.csv", summary)
    controls = []
    old = {(r["case"], r["offset"]): r for r in csv_rows(hn / "controls.csv")}
    for group in ("control", "extra", "spot"):
        rows = [x for x in csv_rows(out / "evaluation.csv") if x["set"] == group]
        for version in ("raw", "guarded"):
            obs = [r for r in rows if "O" in r["want"]]
            controls.append(
                {
                    "set": group,
                    "version": version,
                    "total": len(rows),
                    "correct": sum(x[version] == x["want"] for x in rows),
                    "false": sum(int(x[version + "_false"]) for x in rows),
                    "observations": len(obs),
                    "recovered": sum("O" in r[version] for r in obs),
                    "lost_previous": sum(
                        old[r["case"], r["offset"]]["status"] == "O"
                        and "O" not in r[version]
                        for r in obs
                    )
                    if group == "control"
                    else "",
                    "action": sum(int(x[version + "_action"]) for x in rows)
                    if group == "spot"
                    else "",
                }
            )
    save(out / "controls.csv", controls)
    both = []
    for view in ("original", "corrected-v1"):
        rows = [
            x
            for x in csv_rows(out / "duration-positions.csv")
            if x["view"] == view and x["target_days"] and all(x[a] for a in ARMS)
        ]
        both.append(
            {
                "view": view,
                "common": len(rows),
                **{a: sum(x[a] == x["target_days"] for x in rows) for a in ARMS},
            }
        )
    save(out / "common.csv", both)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
