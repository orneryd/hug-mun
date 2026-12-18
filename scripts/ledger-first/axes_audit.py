"""Separate scoring, exposure and sensitivity audits after graph execution."""

import sys
from collections import Counter
from datetime import date
from pathlib import Path

from axes_trial import decisions
from epoch_audit import paired
from measure import save
from reader import load
from temporal_evaluate import SCOPES, csv_rows


def check(lab, prior, notes):
    raw = load(lab / "axes.json")
    observed = decisions(lab)
    baseline = decisions(lab / "baseline")
    joint = load(lab / "joint.json")
    expected = {r["group"]: r for r in csv_rows(notes / "expected.csv")}
    assert len(expected) == 26
    assert len(baseline) == 3 * len(raw)
    old = load(prior / "cypher.json")[0][:-1] + [
        r[0] for r in load(prior / "bridge-cypher.json")[:48]
    ]
    adjusted = load(prior / "overlap/cypher.json")[0][:-1] + [
        r[0] for r in load(prior / "overlap/bridge-cypher.json")[:48]
    ]
    keys = [r["key"] for r in load(prior / "durations.json")] + [
        r["key"] for r in load(prior / "bridges.json")[:48]
    ]
    control = dict(zip(keys, zip(old, adjusted, strict=True), strict=True))
    assert len(control) == 127
    rows = []
    for i, item in enumerate(raw):
        group = item["group"]
        x = item["row"]
        j = joint[i]
        before, norm, text_only = baseline[3 * i : 3 * i + 3]
        if not group.startswith("fresh"):
            assert (before[0], norm[0]) == control.pop(j["key"])
        stop, projection = observed[i]
        truth = expected.pop(group, None)
        if truth and stop:
            assert (
                truth["accept"] == "0"
                or truth["stop"] == date.fromordinal(stop).isoformat()
            )
        rows.append(
            {
                "group": group,
                "scope": x["scope"],
                "turn": x["turn"],
                "previous": item["prior"],
                "input": item["input"],
                **item["codes"],
                "legacy_role": j["role"],
                "joint": int(before[0] is not None),
                "normalized": int(norm[0] is not None),
                "text_only": int(text_only[0] is not None),
                "axes": int(stop is not None),
                "projection": int(projection is not None),
                "expected": int(truth["accept"]) if truth else "",
                "stop": date.fromordinal(stop or projection).isoformat()
                if stop or projection
                else "",
            }
        )
    assert not control and not expected
    save(lab / "ingestion.csv", rows)
    for cohort in ["beam", "legacy", "fresh"]:
        part = [
            r
            for r in rows
            if (
                "beam"
                if r["group"].startswith("beam")
                else "fresh"
                if r["group"].startswith("fresh")
                else "legacy"
            )
            == cohort
        ]
        print(
            cohort,
            len(part),
            [
                dict(Counter(r[k] for r in part))
                for k in ("identity", "status", "timing")
            ],
        )
        for mode in ("joint", "normalized", "text_only", "axes"):
            print(mode, Counter((r["expected"], r[mode]) for r in part))
    variants = load(lab / "sensitivity.json")
    revised = decisions(lab / "sensitivity")
    assert len(variants) * 2 == len(revised) == 92
    neutral = load(lab / "priority.json")
    neutral_results = decisions(lab / "priority")
    assert len(neutral) == len(neutral_results) == len(variants)
    diagnostic = []
    for i, v in enumerate(variants):
        assert v["index"] == neutral[i]["index"]
        r = rows[v["index"]]
        diagnostic.append(
            {k: r[k] for k in ["scope", "group", "turn", "timing", "axes", "expected"]}
            | {
                "neutral": neutral[i]["role"],
                "neutral_admit": int(neutral_results[i][0] is not None),
                "reverse": v["reverse"],
                "recode": v["recode"],
                "reverse_admit": int(revised[2 * i][0] is not None),
                "recode_admit": int(revised[2 * i + 1][0] is not None),
            }
        )
    save(lab / "sensitivity.csv", diagnostic)
    for cohort, subset in [
        ("controls", [r for r in diagnostic if r["expected"] != ""]),
        ("beam", [r for r in diagnostic if r["expected"] == ""]),
    ]:
        print(cohort, "sensitivity", len(subset))
        for kind in ("timing", "reverse", "recode", "neutral"):
            print(
                kind,
                Counter(r[kind] for r in subset),
                sum(r[kind] != r["timing"] for r in subset),
                sum(r["axes" if kind == "timing" else kind + "_admit"] for r in subset),
            )
    checks = list(csv_rows(lab / "decisions.csv"))
    for subset in [
        checks,
        [r for r in checks if r["name"].rsplit("-", 1)[0] in SCOPES],
    ]:
        print(
            "exposure",
            len(subset),
            [sum(int(r[k]) for r in subset) for k in ("changed", "visible", "shown")],
        )
    print("projected", sum(r["projection"] for r in rows))


if __name__ == "__main__":
    if sys.argv[1] == "checks":
        check(*map(Path, sys.argv[2:]))
    else:
        assert sys.argv[1] == "paired"
        paired(*map(Path, sys.argv[2:]), arms=("epoch", "axes"))
