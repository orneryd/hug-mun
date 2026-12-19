"""Only this pass reads benchmark answers. All numeric outputs are frozen first."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from attach_score import compatible, reference
from clauses import csv_rows
from competing_audit import interval
from hint_duration import days
from measure import save, sha
from reader import load
from resolve_audit import labels
from stage_score import dispatch


def police(notes, out):
    dispatch(notes, out)
    keys = {r["id"]: r for r in csv_rows(notes / "temporal-agreement/routes-key.csv")}
    received = {
        r["id"]: int(r["received"])
        for r in csv_rows(notes / "temporal-agreement/reports.csv")
    }
    totals = defaultdict(Counter)
    for r in csv_rows(out / "delays.csv"):
        key = keys[r["report"]]
        if key["origin"] != key["id"]:
            continue
        c = totals[r["cut"]]
        c["reports"] += 1
        if not r["minutes"]:
            c["withheld"] += 1
            continue
        delta = received[key["id"]] - int(r["minutes"])
        c["stated"] += delta == int(key["minute"])
        error = abs(delta - int(key["truth_minute"]))
        c["exact_truth"] += error == 0
        c["within_one"] += error <= 1
    assert all(c["reports"] == 18 for c in totals.values()) and len(totals) == 2
    save(out / "lag.csv", [{"cut": k, **dict(c)} for k, c in totals.items()])


def run(s, notes, lab, prior, primary=False):
    folder = "results" if primary else "amended"
    out = lab / "output"
    assert (out / "frozen.csv").read_bytes() == (
        notes / "temporal-fact-times" / folder / "frozen.csv"
    ).read_bytes()
    for r in csv_rows(out / "frozen.csv"):
        assert sha(out / r["file"]) == r["sha256"]
    police(notes, out)
    root = s / "beam-full-2026-12-17"
    targets = {n: (g, reference(q)) for n, q, _, g in labels(root) if g}
    assert len(targets) == 195
    dates = {
        int(r["slot"]): [int(r[k]) for k in ("year", "month", "day")]
        for r in csv_rows(prior / "prior/follow/dates.csv")
    }
    base = {r["name"]: r for r in csv_rows(prior / "output/plain.csv")}
    preds = csv_rows(out / "predictions.csv")
    assert len(base) == 200 and len(preds) == 400
    rows = [
        {"name": r["name"], "days": r["days"], "arm": "plain"} for r in base.values()
    ] + preds
    totals = defaultdict(Counter)
    roles = defaultdict(Counter)
    calendar = defaultdict(Counter)
    positive = defaultdict(dict)
    issued = []
    for r in rows:
        name, arm = r["name"], r["arm"]
        old = base[name]
        c = totals[arm]
        c["questions"] += 1
        mapped = name in targets
        c["mapped"] += mapped
        c["issued"] += bool(r["days"])
        nhit = ndate = nready = 0
        for k in "ab":
            if arm == "versions":
                q = roles[r[k + "_ask"]]
                q["asked"] += 1
                q["selected"] += int(r[k + "_slot"]) != 0
                q["same_type"] += r[k + "_ask"] == r[k + "_fact"] != "UNKNOWN"
                q["supported"] += int(r[k + "_support"])
                q["unambiguous"] += int(r[k + "_support"]) and int(r[k + "_unique"])
                q["complete"] += int(r[k + "_ready"])
            if not mapped:
                continue
            g, points = targets[name]
            slot = int(old[k + "_slot"])
            hit = bool(slot and int(old[k]) in g["ab".index(k)])
            day = hit and compatible(dates[slot], points["ab".index(k)])
            if arm == "plain":
                ok = int(old[k + "_usable"])
            else:
                ok = int(
                    any(
                        int(r[z + "_slot"]) == slot // 2 and r[z + "_ready"] == "1"
                        for z in "ab"
                    )
                )
            nhit += hit
            ndate += day
            nready += ok
            c["ready_dated"] += ok and day
        c["sources"] += nhit
        c["dates"] += ndate
        c["ready"] += nready
        c["paired_sources"] += nhit == 2
        c["paired_dates"] += ndate == 2
        c["paired_ready"] += nready == 2
        scope, num = name.rsplit("-", 1)
        for view, data in (
            ("original", root / "data"),
            ("corrected-v1", prior / "prior/prior/corrected"),
        ):
            rubric = load(data / scope / "rubrics.json")["temporal_reasoning"][
                int(num) - 1
            ]["rubric"][0]
            expected = days(rubric)
            sent = r["days"] != ""
            equal = bool(sent and expected is not None and int(r["days"]) == expected)
            if sent:
                issued.append(
                    {
                        "name": name,
                        "arm": arm,
                        "view": view,
                        "days": r["days"],
                        "exact_target": int(expected is not None),
                        "equal": int(equal),
                        "sources": nhit,
                        "dates": ndate,
                    }
                )
            for split in ("all", "without_known"):
                if split == "without_known" and name == "100K-03-1":
                    continue
                t = calendar[arm, view, split]
                t["panel"] += 1
                if expected is None:
                    t["unscorable_issued"] += sent
                    continue
                t["labels"] += 1
                t["correct"] += equal
                t["both_sources_correct"] += equal and nhit == 2
                t["wrong"] += sent and not equal
                t["withheld"] += not sent
                positive[arm, view, split][name] = int(equal and nhit == 2)
    assert len(totals) == 3 and all(
        c["questions"] == 200 and c["paired_sources"] == 32 and c["paired_dates"] == 29
        for c in totals.values()
    )
    assert all(
        c["labels"] == 121 for (_, _, split), c in calendar.items() if split == "all"
    )
    save(out / "summary.csv", [{"arm": a, **dict(c)} for a, c in totals.items()])
    save(out / "roles.csv", [{"role": a, **dict(c)} for a, c in sorted(roles.items())])
    save(
        out / "calendar.csv",
        [
            {"arm": a, "view": v, "split": split, **dict(c)}
            for (a, v, split), c in calendar.items()
        ],
    )
    if issued:
        save(out / "issued.csv", issued)
    save(
        out / "paired.csv",
        [
            {
                "view": v,
                "split": split,
                **interval(positive["plain", v, split], positive["versions", v, split]),
            }
            for v in ("original", "corrected-v1")
            for split in ("all", "without_known")
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:5]), primary=sys.argv[5:] == ["--primary"])
