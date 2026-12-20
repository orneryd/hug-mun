"""Read evaluation labels only after validating the fixed duration and clock files."""

import sys
from collections import Counter
from itertools import product
from pathlib import Path

from clauses import csv_rows
from competing_audit import interval
from date_links_trial import METHODS, NAME
from dial_score import movement_counts
from elapsed import MODES
from elapsed_trial import CLOCK_MODES, STUDY_ID
from hint_duration import days
from identity_slots_dates import verify
from measure import save, sha
from qualified_follow import expanded
from reader import load
from recursive_reports import READERS
from source_reader_score import outcome


def reports(notes, lab, modes=CLOCK_MODES):
    key = {r["id"]: r for r in csv_rows(notes / "temporal-agreement/routes-key.csv")}
    cases = csv_rows(lab / "police.csv")
    save(
        lab / "motion.csv",
        movement_counts(notes, [x for x in cases if x["mode"] == modes[0]], ["move"]),
    )
    rows = []
    for cut, mode in product(("arrival", "final"), modes):
        c = Counter()
        for x in cases:
            if x["cut"] != cut or x["mode"] != mode:
                continue
            y = key[x["report"]]
            if y["origin"] != y["id"]:
                assert (
                    x["reason"] == "relay"
                    and x["vehicle"] == "0"
                    and x["minute"] == "U"
                )
                c["relay"] += 1
                continue
            c["n"] += 1
            vehicle = (
                "correct"
                if "v" + x["vehicle"] == y["entity"]
                else "wrong"
                if int(x["vehicle"])
                else x["status"]
            )
            c[vehicle] += 1
            c["withheld"] += x["vehicle"] == "0"
            t = outcome(x["minute"], int(y["truth_minute"]))
            c["time_" + t] += 1
            c["reason_" + x["reason"]] += 1
            if x["vehicle"] != "0" and t != "withheld":
                c[
                    "joint_right"
                    if vehicle == "correct" and t == "right"
                    else "joint_wrong"
                ] += 1
        assert c["n"] == 18 and c["relay"] == 2
        rows.append(
            {
                "cut": cut,
                "mode": mode,
                **{
                    k: c[k]
                    for k in (
                        "n",
                        "relay",
                        "correct",
                        "wrong",
                        "ambiguous",
                        "unknown",
                        "conflict",
                        "withheld",
                        "time_right",
                        "time_wrong",
                        "time_withheld",
                        "reason_ambiguous",
                        *(["reason_absent"] if modes == ("nearest",) else []),
                        "reason_outside",
                        "reason_unknown",
                        "reason_conflict",
                        "reason_qualified",
                        "reason_unspecified",
                        "joint_right",
                        "joint_wrong",
                    )
                },
            }
        )
    save(lab / "clocks.csv", rows)


def summarize_links(notes, root, lab, outputs):
    for f in ("alternatives.csv", "hits.csv"):
        assert sha(root / f) == sha(notes / NAME / f)
    matched = {(r["name"], r["arm"]): r for r in csv_rows(root / "hits.csv")}
    records = []
    for r in csv_rows(root / "alternatives.csv"):
        if r["mode"] != "linked":
            continue
        n, arm = r["name"], r["arm"]
        options = [
            outputs[n, arm, m] for m in METHODS if int(matched[n, arm][m + "_disjoint"])
        ]
        assert bool(options) == bool(int(r["hit"]))
        assert any(int(o["both_years"]) for o in options) == bool(int(r["years"]))
        if not options or int(r["years"]):
            continue
        base = {
            "name": n,
            "arm": arm,
            "eligible": int(any(int(o["eligible"]) for o in options)),
            "same_handles": int(any(int(o["agree"]) for o in options)),
        }
        for mode in MODES:
            values = {o[mode] for o in options if o[mode] != "U"}
            count = max(int(o[mode + "_count"]) for o in options)
            records.append(
                {
                    **base,
                    "mode": mode,
                    "has_value": int(bool(values)),
                    "multiple_gaps": int(count > 1),
                    "no_path": int(count == 0),
                    "eligible_value": int(
                        any(o[mode + "_eligible"] != "U" for o in options)
                    ),
                    "rival_answers": int(len(values) > 1),
                    "different_from_same": int(
                        any(
                            o[mode] != "U" and o["same"] != "U" and o["same"] != o[mode]
                            for o in options
                        )
                    ),
                }
            )
    save(lab / "missing.csv", records)
    totals = []
    for arm, mode in product(READERS, MODES):
        block = [r for r in records if r["arm"] == arm and r["mode"] == mode]
        assert len(block) == 42
        totals.append(
            {
                "arm": arm,
                "mode": mode,
                "n": len(block),
                **{
                    k: sum(x[k] for x in block)
                    for k in block[0]
                    if k not in ("name", "arm", "mode")
                },
            }
        )
    save(lab / "availability.csv", totals)
    return matched


def score(s, notes, prior, root, lab):
    verify(notes, lab, "seal.csv", STUDY_ID)
    reports(notes, lab)
    outputs = {
        (r["name"], r["arm"], r["method"]): r for r in csv_rows(lab / "answers.csv")
    }
    assert len(outputs) == 800
    hits = summarize_links(notes, root, lab, outputs)
    numeric(
        s,
        prior,
        lab,
        outputs,
        hits,
        [
            ("checked", ["explicit_checked", "evidence_checked", "confirmed"]),
            ("sensitivity", [x + "_eligible" for x in MODES]),
            ("literal", MODES),
        ],
    )


def anchor(s, notes, prior, root, work):
    lab = work / "anchor"
    verify(notes, lab, "seal.csv", STUDY_ID + "/anchor")
    reports(notes, lab, ("nearest",))
    outputs = {
        (r["name"], r["arm"], r["method"]): r for r in csv_rows(lab / "answers.csv")
    }
    assert len(outputs) == 800
    assert sha(root / "hits.csv") == sha(notes / NAME / "hits.csv")
    hits = {(r["name"], r["arm"]): r for r in csv_rows(root / "hits.csv")}
    numeric(
        s,
        prior,
        lab,
        outputs,
        hits,
        [
            (
                "sensitivity",
                ["explicit_checked", "within_eligible", "nearest_eligible"],
            ),
            ("literal", ["explicit", "within", "nearest"]),
        ],
    )
    counts = []
    for arm, method, policy in product(READERS, METHODS, ("within", "nearest")):
        block = [
            r for r in outputs.values() if r["arm"] == arm and r["method"] == method
        ]
        c = Counter(r[policy + "_" + side] for r in block for side in ("a", "b"))
        assert sum(c.values()) == 400
        counts.append(
            {
                "arm": arm,
                "method": method,
                "policy": policy,
                **{
                    k: c[k]
                    for k in (
                        "unselected",
                        "explicit",
                        "absent",
                        "invalid",
                        "ambiguous",
                        "placed",
                    )
                },
                "pairs": sum(x[policy] != "U" for x in block),
            }
        )
    save(lab / "placements.csv", counts)


def numeric(s, prior, lab, outputs, hits, groups):
    metrics = []
    changes = []
    for view, path in [
        ("original", s / "beam-full-2026-12-17/data"),
        ("corrected-v1", prior / "corrected"),
    ]:
        texts = {}
        for name, _, _ in outputs:
            if name in texts:
                continue
            scope, num = name.rsplit("-", 1)
            texts[name] = load(path / scope / "rubrics.json")["temporal_reasoning"][
                int(num) - 1
            ]["rubric"][0]
        assert len(texts) == 200
        for scale, parse, count in [("expanded", expanded, 150), ("narrow", days, 121)]:
            targets = {n: parse(t) for n, t in texts.items()}
            for arm, method in product(READERS, METHODS):
                subset = {
                    n: outputs[n, arm, method]
                    for n, y in targets.items()
                    if y is not None
                }
                assert len(subset) == count
                for family, columns in groups:
                    for column in columns:
                        vals = {
                            n: outcome(r[column], targets[n]) for n, r in subset.items()
                        }
                        if column == columns[0]:
                            baseline = vals
                        meta = {
                            "view": view,
                            "scale": scale,
                            "arm": arm,
                            "method": method,
                            "family": family,
                            "column": column,
                        }
                        counts = Counter(vals.values())
                        anchored = {
                            n: int(
                                hits.get((n, arm), {}).get(
                                    "winner"
                                    if column == "cross"
                                    else method + "_disjoint",
                                    0,
                                )
                            )
                            for n in vals
                        }
                        comp = interval(
                            {k: int(v == "right") for k, v in baseline.items()},
                            {k: int(v == "right") for k, v in vals.items()},
                        )
                        metrics.append(
                            {
                                **meta,
                                **{
                                    k: counts[k] for k in ("right", "wrong", "withheld")
                                },
                                "matched_right": sum(
                                    anchored[n] and v == "right"
                                    for n, v in vals.items()
                                ),
                                "added_errors": sum(
                                    v == "wrong" and baseline[n] != "wrong"
                                    for n, v in vals.items()
                                ),
                                **comp,
                            }
                        )
                        if scale == "expanded" and family != "literal":
                            for n, v in vals.items():
                                if baseline[n] != v:
                                    changes.append(
                                        {
                                            **meta,
                                            "name": n,
                                            "before": baseline[n],
                                            "after": v,
                                            "matched": anchored[n],
                                        }
                                    )
    save(lab / "scores.csv", metrics)
    if changes:
        save(lab / "changes.csv", changes)


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
    anchor(*map(Path, sys.argv[1:]))
