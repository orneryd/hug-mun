"""Read source labels and original/corrected mock grades after both panels are frozen."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from clauses import csv_rows
from frame_trial import ARMS
from measure import save, sha
from reader import digest, load
from resolve_audit import labels

ALL = (*ARMS, "calendar")


def interval(paired):
    # Resample conversations, retaining both questions and both endpoint positions.
    matrix = np.array(list(paired.values()), dtype=float)
    draws = np.random.default_rng(20261218).integers(
        0, len(matrix), (10000, len(matrix))
    )
    totals = matrix[draws].sum(axis=1)
    return [
        round(float(v), 3)
        for v in np.percentile(100 * totals[:, 0] / totals[:, 1], [2.5, 97.5])
    ]


def grade(b, old, prev, lab, n):
    credit = old / "base/notes/temporal-compounds/credit.csv"
    assert sha(credit) == sha(
        Path(__file__).resolve().parents[2]
        / "notes/ai-generated/temporal-compounds/revised/credit.csv"
    )
    answers = {r["name"]: r for r in csv_rows(credit) if r["arm"] == "replace"}
    packets = load(prev / "split/packets.json")
    gold = {name: g for name, _, _, g in labels(b)}
    rows = load(lab / "panel.json")
    alt = load(lab / "date-panel.json")
    assert len(rows) == len(alt) == len(answers) == 200
    scores = {a: Counter() for a in ALL}
    bootstrap = {a: defaultdict(lambda: [0, 0]) for a in ALL}
    outcomes = []
    changes = []
    dated = 0
    for r, d in zip(rows, alt, strict=True):
        name = r["name"]
        scope = name.rsplit("-", 1)[0]
        assert d["name"] == name and r["reader"] == d["reader"] == digest(packets[name])
        answer = answers[name]
        assert r["packet"] == d["packet"] == answer["packet"] and r["chars"] <= 16000
        x, y = r["sides"]
        dated += int(bool(x["dated"] and y["dated"] and x["strict"] != y["strict"]))
        for j, (s, ds) in enumerate(zip(r["sides"], d["sides"], strict=True)):
            views = s["views"] | {"calendar": ds["views"]["strict"]}
            target = gold[name][j] if gold[name] else None
            if target is not None:
                assert len(target) > 0
            selected = {a: v[0] if v else 0 for a, v in views.items()}
            hits = (
                {a: int(selected[a] in target) for a in ALL}
                if target is not None
                else {}
            )
            for arm, v in views.items():
                c = scores[arm]
                c["sides"] += 1
                c["moved"] += int(v != views["hybrid"])
                if target is None:
                    continue
                c["eligible"] += 1
                c["first"] += hits[arm]
                c["top24"] += int(bool(set(v) & target))
                diff = hits[arm] - hits["details"]
                c["win"] += int(diff > 0)
                c["loss"] += int(diff < 0)
                bootstrap[arm][scope][0] += diff
                bootstrap[arm][scope][1] += 1
            if len(set(selected.values())) > 1:
                changes.append(
                    {
                        "name": name,
                        "side": "AB"[j],
                        **selected,
                        **{a + "_hit": hits.get(a, "") for a in ALL},
                    }
                )
            outcomes.append(
                {
                    "name": name,
                    "side": "AB"[j],
                    **{
                        k: s[k]
                        for k in (
                            "why",
                            "complete",
                            "candidates",
                            "matches",
                            "strict",
                            "loose",
                        )
                    },
                    "calendar": ds["strict"],
                    "full_date": int(bool(s["dated"])),
                    "first_hit": hits.get("strict", ""),
                    "cited_selected": int(s["strict"] in target)
                    if target and s["strict"]
                    else "",
                }
            )
    summary = []
    for arm, c in scores.items():
        assert c["eligible"] == 390 and c["sides"] == 400 and c["top24"] == 301
        low, high = interval(bootstrap[arm])
        summary.append({"arm": arm, **c, "delta_low_pp": low, "delta_high_pp": high})
    assert scores["hybrid"]["first"] == 188 and scores["details"]["first"] == 191
    report = []
    for view in ("original", "corrected"):
        report.append(
            {
                "view": view,
                "unchanged": len(rows),
                "max_chars": max(x["chars"] for x in rows),
                "credit": sum(float(x[view]) for x in answers.values()),
                "prior_direct": sum(int(x["direct"]) for x in answers.values()),
                "new_full_date_pairs": dated,
            }
        )
    print(summary, report)
    print(
        "strict returns",
        sum(bool(x["strict"]) for x in outcomes),
        "correct",
        sum(x["cited_selected"] or 0 for x in outcomes),
        "unknown",
        sum(bool(x["strict"]) and x["cited_selected"] == "" for x in outcomes),
    )
    save(n / "endpoints.csv", outcomes)
    save(n / "changes.csv", changes)
    save(n / "scores.csv", summary)
    save(n / "answer-replay.csv", report)
    save(
        n / "manifest.csv",
        [
            {"file": key, "sha256": sha(lab / key)}
            for key in (
                "statements.csv",
                "queries.csv",
                "date-codes.csv",
                "examples.csv",
                "panel.json",
                "date-panel.json",
                "gate.csv",
            )
        ],
    )


if __name__ == "__main__":
    grade(*map(Path, sys.argv[1:]))
