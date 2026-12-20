"""References are consulted only after selection has been sealed."""

import sys
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path

from attach_score import compatible, reference
from claim_scope_trial import POLICIES
from clauses import csv_rows
from competing_audit import interval
from event_year_score import police
from hint_duration import days
from measure import save, sha
from qualified_follow import expanded
from reader import load
from recursive_reports import READERS, STUDY
from report_answers import prepare
from resolve_audit import labels
from source_reader_score import outcome


def sources(s, notes, prior, lab, policies=POLICIES):
    refs = {n: (g, reference(q)) for n, q, _, g in labels(s / "beam-full-2026-12-17")}
    available = defaultdict(list)
    for r in csv_rows(lab / "options.csv"):
        available[r["name"], r["arm"], r["policy"], int(r["side"])].append(
            (int(r["choice"]) - 1, int(r["mention"]) - 1, r["state"] != "partial")
        )
    selectors = {
        (x["name"], x["arm"], x["method"]): (int(x["a"]) - 1, int(x["b"]) - 1)
        for x in csv_rows(prior / "answer-decisions.csv")
    }
    rows = []
    for n, arm, bank, _, _, _ in prepare(s, notes, prior, STUDY, READERS):
        groups, dates = refs[n]
        if not groups:
            continue
        for mode in policies:
            matches = []
            for side in range(2):
                matches.append(
                    [
                        (i, full)
                        for i, j, full in available[n, arm, mode, side]
                        if bank[i]["turn"] in groups[side]
                        and compatible(bank[i]["dates"][j], dates[side])
                    ]
                )
            pairs = {(i, j): a and b for (i, a), (j, b) in product(*matches) if i != j}
            row = {
                "name": n,
                "arm": arm,
                "policy": mode,
                "eligible": int(bool(pairs)),
                "full": int(any(pairs.values())),
            }
            for m in ("first", "qwen"):
                pick = selectors[n, arm, m]
                row[m] = int(pick in pairs)
                row[m + "_full"] = int(pairs.get(pick, False))
            rows.append(row)
    assert len(rows) == 195 * len(READERS) * len(policies)
    save(lab / "source-hits.csv", rows)
    totals = []
    for arm in READERS:
        control = {
            r["name"]: r["eligible"]
            for r in rows
            if r["arm"] == arm and r["policy"] == "baseline"
        }
        for p in policies:
            panel = [r for r in rows if r["arm"] == arm and r["policy"] == p]
            diff = interval(control, {r["name"]: r["eligible"] for r in panel})
            totals.append(
                {
                    "arm": arm,
                    "policy": p,
                    **{
                        k: sum(r[k] for r in panel)
                        for k in (
                            "eligible",
                            "full",
                            "first",
                            "first_full",
                            "qwen",
                            "qwen_full",
                        )
                    },
                    **diff,
                }
            )
    save(lab / "sources.csv", totals)
    return {(r["name"], r["arm"], r["policy"]): r for r in rows}


def score(s, notes, prior, lab):
    assert sha(lab / "seal.csv") == sha(notes / "temporal-event-scope/seal.csv")
    for row in csv_rows(lab / "seal.csv"):
        assert sha(lab / row["file"]) == row["sha256"]
    for mode in ("global", "local"):
        police(notes, lab / mode)
    hits = sources(s, notes, prior, lab)
    numeric(s, notes, prior, lab, hits)


def numeric(s, notes, prior, lab, hits, explicit="checked"):
    old = {
        (x["name"], x["arm"], x["method"]): x
        for x in csv_rows(notes / "temporal-event-year/predictions.csv")
    }
    results = csv_rows(lab / "answers.csv")
    for x in results:
        if x["policy"] == "baseline":
            y = old.pop((x["name"], x["arm"], x["method"]))
            assert x[explicit] == y["anchored"] and x["conditional"] == y["same_year"]
    assert not old
    totals = []
    changes = []
    for view, root in (
        ("original", s / "beam-full-2026-12-17/data"),
        ("corrected-v1", prior / "corrected"),
    ):
        targets = {}
        for x in results:
            n = x["name"]
            if n not in targets:
                scope, num = n.rsplit("-", 1)
                targets[n] = load(root / scope / "rubrics.json")["temporal_reasoning"][
                    int(num) - 1
                ]["rubric"][0]
        for mode, parse, count in (("expanded", expanded, 150), ("narrow", days, 121)):
            labels_by_name = {n: parse(t) for n, t in targets.items()}
            for arm, method, column in product(
                READERS, ("qwen", "first"), (explicit, "conditional")
            ):
                scores = defaultdict(dict)
                for x in results:
                    n = x["name"]
                    if (
                        x["arm"] == arm
                        and x["method"] == method
                        and labels_by_name[n] is not None
                    ):
                        scores[x["policy"]][n] = outcome(x[column], labels_by_name[n])
                before = scores["baseline"]
                for p, values in scores.items():
                    assert len(values) == count
                    c = Counter(values.values())
                    meta = {
                        "view": view,
                        "mode": mode,
                        "arm": arm,
                        "method": method,
                        "column": column,
                        "policy": p,
                    }
                    paired = interval(
                        {n: int(v == "right") for n, v in before.items()},
                        {n: int(v == "right") for n, v in values.items()},
                    )
                    matched = 0
                    for n, v in values.items():
                        ok = hits.get((n, arm, p), {}).get(method, 0)
                        matched += int(v == "right" and ok)
                        if v != before[n]:
                            changes.append(
                                {
                                    **meta,
                                    "name": n,
                                    "before": before[n],
                                    "after": v,
                                    "matched": ok,
                                }
                            )
                    totals.append(
                        {
                            **meta,
                            **{k: c[k] for k in ("right", "wrong", "withheld")},
                            "matched_right": matched,
                            "new_errors": sum(
                                v == "wrong" and before[n] != "wrong"
                                for n, v in values.items()
                            ),
                            "removed_errors": sum(
                                v != "wrong" and before[n] == "wrong"
                                for n, v in values.items()
                            ),
                            **paired,
                        }
                    )
    save(lab / "scores.csv", totals)
    if changes:
        save(lab / "changes.csv", changes)


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
