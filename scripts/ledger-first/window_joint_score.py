"""Post-seal pair, support and arithmetic diagnostics for each budget."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from attach_score import compatible, gap, reference
from clauses import csv_rows
from competing_audit import interval
from hint_duration import days
from measure import save, sha
from qualified_follow import expanded
from reader import load
from resolve_audit import labels
from window_pack import CAPS
from window_trial import records


def evaluate(s, notes, lab, overlay):
    for f in ("seal.csv", "joint-seal.csv"):
        assert sha(lab / f) == sha(notes / "temporal-attention-window/results" / f)
        for r in csv_rows(lab / f):
            assert sha(lab / r["file"]) == r["sha256"]
    choices = {(r["name"], r["arm"], r["side"]): r for r in csv_rows(lab / "joint.csv")}
    refs = {n: (g, reference(q)) for n, q, _, g in labels(s / "beam-full-2026-12-17")}
    baseline = {
        r["name"]: r["days"]
        for r in csv_rows(notes / "temporal-activity-action/results/predictions.csv")
        if r["arm"] == "prior"
    }
    counts = defaultdict(Counter)
    calendar = defaultdict(Counter)
    matches = defaultdict(dict)
    changed = []
    trace = []
    detected = {}
    for n, arm, bank, _, _ in records(s, notes, lab):
        scope, num = n.rsplit("-", 1)
        g, dates = refs[n]
        targets = {}
        for view, source in (
            ("original", s / "beam-full-2026-12-17/data"),
            ("corrected-v1", overlay),
        ):
            text = load(source / scope / "rubrics.json")["temporal_reasoning"][
                int(num) - 1
            ]["rubric"][0]
            for mode, parser in (("strict", days), ("expanded", expanded)):
                targets[view, mode] = parser(text)

        def stamp(j, bank=bank):
            if not j or not bank[j].src["day"]:
                return None
            w = bank[j].src
            return [w["year"], *divmod(w["day"], 100)]

        outcome = {}
        for method in ("local", "distinct", "union", "joint", "cross", "gate"):
            if method == "cross" and not arm.startswith("deep"):
                continue
            if method == "gate":
                value = int(baseline[n]) if baseline[n] else None
            else:
                sel = [int(choices[n, arm, k][method]) for k in "ab"]
                if method in ("joint", "distinct"):
                    assert not sel[0] or sel[0] != sel[1]
                a, b = map(stamp, sel)
                diff = gap(a, b)
                value = abs(diff) if diff is not None else None
                if g:
                    checks = [
                        bool(
                            j
                            and bank[j].turn in g[i]
                            and compatible(stamp(j), dates[i])
                        )
                        for i, j in enumerate(sel)
                    ]
                    good = all(checks)
                    matches[arm, method][n] = int(good)
                    c = counts[arm, method]
                    c["n"] += 1
                    c["events"] += sum(checks)
                    c["same"] += bool(sel[0] and sel[0] == sel[1])
                    c["both"] += good
                    c["both_years"] += good and value is not None
                    c["withheld_side"] += 0 in sel
                    outcome[method] = int(good)
                    if arm.startswith("deep") and method == "local":
                        uid = {j: (w.turn, tuple(w.words)) for j, w in bank.items()}
                        detected[n, arm] = ({*uid.values()}, [uid.get(j) for j in sel])
            for (view, mode), expected in targets.items():
                if expected is None:
                    continue
                v = calendar[arm, method, view, mode]
                v["labels"] += 1
                v["right"] += value == expected
                v["wrong"] += value is not None and value != expected
                v["withheld"] += value is None
        if g:
            trace.append(dict(name=n, arm=arm, **({"cross": ""} | outcome)))
    assert len(trace) == 1170 and all(v["n"] == 195 for v in counts.values())
    assert all(len(v) == 195 for v in matches.values())
    for n, after in matches["deep32", "local"].items():
        pool, old = detected[n, "deep16"]
        _, new = detected[n, "deep32"]
        changed.append(
            {
                "name": n,
                "before": matches["deep16", "local"][n],
                "after": after,
                "different": sum(x != y for x, y in zip(old, new, strict=True)),
                "new_passage": sum(y is not None and y not in pool for y in new),
            }
        )
    comparisons = []
    for left, right in (
        ("base", "chars"),
        ("base", "both"),
        ("base", "deep32"),
        ("deep16", "deep32"),
    ):
        x, y = matches[left, "joint"], matches[right, "joint"]
        comparisons.append(
            dict(
                before=left,
                after=right,
                delta=sum(y.values()) - sum(x.values()),
                **interval(x, y),
            )
        )
    save(lab / "joint-depth.csv", comparisons)
    save(lab / "changes.csv", changed)
    save(lab / "pair-hits.csv", trace)
    save(
        lab / "joint-scores.csv",
        [dict(arm=a, method=b, **c) for (a, b), c in counts.items()],
    )
    checks = []
    for arm in CAPS:
        for method in ("distinct", "union", "joint"):
            checks.append(
                dict(
                    arm=arm,
                    method=method,
                    **interval(matches[arm, "local"], matches[arm, method]),
                )
            )
    save(lab / "joint-paired.csv", checks)
    save(
        lab / "duration.csv",
        [
            dict(arm=a, method=b, view=v, mode=m, **c)
            for (a, b, v, m), c in calendar.items()
        ],
    )
    for (a, b, v, m), c in calendar.items():
        assert c["labels"] == (121 if m == "strict" else 150)
        if b == "gate":
            assert c["wrong"] == 0 and c["right"] == (1 if m == "strict" else 2)


if __name__ == "__main__":
    evaluate(*map(Path, sys.argv[1:]))
