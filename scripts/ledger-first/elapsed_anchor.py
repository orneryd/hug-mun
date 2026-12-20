"""Exploratory nearest visible complete date. No batch metadata or event promotion."""

import json
import sys
from datetime import date, datetime
from pathlib import Path

from clauses import csv_rows
from date_links_trial import METHODS, NAME
from elapsed import elapsed_clock
from elapsed_trial import STUDY_ID
from event_year import consensus
from event_year_trial import walk
from identity_slots_dates import verify
from measure import save, sha
from recursive_reports import READERS, STUDY
from report_answers import prepare
from specialist_extract import fictional

ARMS = ("within", "nearest")


def nearest(values):
    if not values:
        return []
    limit = min(k for k, _ in values)
    return sorted({v for k, v in values if k == limit})


def place(stamp, t, anchors, local):
    y, m, d = stamp
    if y:
        return "explicit", [tuple(stamp)]
    refs = nearest([(abs(t - k), day) for k, day in anchors if not local or t == k])
    if not refs:
        return "absent", []
    proposed = set()
    for ref in refs:
        candidates = []
        for year in (ref.year - 1, ref.year, ref.year + 1):
            try:
                trial = date(year, m, d)
            except ValueError:
                continue
            candidates.append((abs((trial - ref).days), (year, m, d)))
        if not candidates:
            return "invalid", []
        proposed.update(nearest(candidates))
    return ("placed" if len(proposed) == 1 else "ambiguous"), sorted(proposed)


def resolve_clock(x, prior, ref, cut):
    receipt = int(x["received"])
    reason, gaps = elapsed_clock(x["text"], ref, receipt, 1440)
    if reason != "ambiguous":
        return reason, [receipt - v for v in gaps]
    refs = nearest(
        [
            (abs(receipt - t), minute)
            for t, minute in prior
            if cut == "final" or t <= receipt
        ]
    )
    if not refs:
        return "absent", []
    possible = sorted(
        {
            value
            for anchor in refs
            for value in nearest(
                [(abs(receipt - v - anchor), receipt - v) for v in gaps]
            )
        }
    )
    return ("selected" if len(possible) == 1 else "ambiguous"), possible


def police(notes, root, lab):
    reports, spec = fictional(notes / "temporal-agreement")
    ref = datetime.fromisoformat(spec["reference"])
    origin = ref.hour * 60 + ref.minute
    old = csv_rows(root / "police.csv")
    ticks = {r["id"]: int(r["received"]) for r in reports}
    lookup = {r["id"]: r for r in reports}
    prior = [
        (ticks[r["report"]], int(r["minute"]))
        for r in old
        if r["cut"] == "arrival" and r["mode"] == "explicit" and r["minute"] != "U"
    ]
    rows = []
    for r in old:
        if r["mode"] != "m720":
            continue
        x = lookup[r["report"]]
        why, choices = resolve_clock(x, prior, origin, r["cut"])
        value = consensus(choices)
        rows.append(
            {
                **r,
                "mode": "nearest",
                "minute": value if value is not None else "U",
                "delay": ticks[x["id"]] - value if value is not None else "U",
                "possible": len(choices),
                "reason": why,
            }
        )
    assert len(rows) == 40
    save(lab / "police.csv", rows)


def predict(s, notes, prior, links, root):
    verify(notes, root, "seal.csv", STUDY_ID)
    verify(notes, links, "seal.csv", NAME)
    lab = root / "anchor"
    lab.mkdir()
    police(notes, root, lab)
    frozen = {
        (r["name"], r["arm"], r["method"]): r
        for r in csv_rows(links / "picks.csv")
        if r["policy"] == "disjoint"
    }
    old = {
        (r["name"], r["arm"], r["method"]): r for r in csv_rows(root / "answers.csv")
    }
    paths = {}
    rows = []
    checks = []
    for name, arm, bank, _, _, _ in prepare(s, notes, prior, STUDY, READERS):
        anchors = {(x["turn"], date(*d)) for x in bank for d in x["dates"] if d[0]}
        for method in METHODS:
            pick = frozen.pop((name, arm, method))
            base = old.pop((name, arm, method))
            record = {
                k: base[k]
                for k in (
                    "name",
                    "arm",
                    "method",
                    "eligible",
                    "explicit",
                    "explicit_checked",
                )
            }
            for policy in ARMS:
                pair = []
                for k, h in zip("ab", "ij", strict=True):
                    if pick["allowed"] == "0":
                        reason, options = "unselected", []
                    else:
                        x = bank[int(pick[k]) - 1]
                        reason, options = place(
                            x["dates"][int(pick[h]) - 1],
                            x["turn"],
                            anchors,
                            policy == "within",
                        )
                    record[policy + "_" + k] = reason
                    years = [v[0] for v in options]
                    checks.append([years, False, True, consensus(years), None])
                    if len(options) == 1:
                        pair.append(options[0])
                paths[len(paths)] = [tuple(pair)] if len(pair) == 2 else []
            rows.append(record)
    assert not frozen and not old and len(rows) == 800 and len(checks) == 3200
    distances = walk(prior, lab, paths)
    for i, row in enumerate(rows):
        for j, policy in enumerate(ARMS):
            result = consensus(distances[i * len(ARMS) + j])
            raw = result if result is not None else "U"
            row[policy] = raw
            row[policy + "_eligible"] = raw if int(row["eligible"]) else "U"
            if row["explicit"] != "U":
                assert str(raw) == row["explicit"]
    save(lab / "answers.csv", rows)
    (lab / "checks.jsonl").write_text("".join(json.dumps(x) + "\n" for x in checks))
    save(
        lab / "seal.csv",
        [
            {"file": f, "sha256": sha(lab / f)}
            for f in (
                "answers.csv",
                "police.csv",
                "chain.csv",
                "dated.csv",
                "arcs.csv",
                "checks.jsonl",
            )
        ],
    )


if __name__ == "__main__":
    predict(*map(Path, sys.argv[1:]))
