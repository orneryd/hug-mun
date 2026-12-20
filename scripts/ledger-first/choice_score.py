"""Offline rubric comparison, retrieval losses and per-conversation uncertainty."""

import sys
from collections import Counter
from pathlib import Path
from statistics import mean

from attach_score import compatible, reference
from choice_gate import ARMS, check
from choice_ingest import rows as windows
from choice_reader import prepare
from clauses import csv_rows
from competing_audit import interval
from dial_score import movement_counts
from hint_duration import days
from measure import save, sha
from qualified_follow import expanded
from reader import load
from resolve_audit import labels
from source_reader_score import outcome


def parity(lab):
    durations, controls = load(lab / "lean.json")
    assert len(durations) == 400 and len(controls) == 20
    assert durations == [
        [None if r[k] == "U" else int(r[k]) for k in ("calendar", "strict")]
        for r in csv_rows(lab / "decisions.csv")
    ]
    assert controls == [int(r["qwen"]) for r in csv_rows(lab / "reports.csv")]


def paired(left, right):
    return int(any(a != b for a in left for b in right))


def retrieval(s, notes, lab, decisions):
    refs = {n: (g, reference(q)) for n, q, _, g in labels(s / "beam-full-2026-12-17")}
    previous = {
        r["name"]: int(r["joint"])
        for r in csv_rows(notes / "temporal-attention-window/results/pair-hits.csv")
        if r["arm"] == "base"
    }
    rows = []
    audit = []
    source_hits = []
    turns = {r["name"]: set(map(int, r["turns"].split())) for r in windows(notes)}
    for n, q, targets, bank, lists in prepare(s, notes, lab):
        if not q or not refs[n][0]:
            continue
        groups, dates = refs[n]
        source_options = [
            {i for i in ids if bank[i]["turn"] in g}
            for ids, g in zip(lists, groups, strict=True)
        ]
        item = {
            "name": n,
            "both_turns": int(all(g & turns[n] for g in groups)),
            "reference_dates": int(all(dates)),
            "shortlist": paired(*source_options),
        }
        for arm in ARMS:
            selected = decisions[n, arm]
            item[arm] = paired(
                *[
                    {int(selected[side]) - 1} & ids
                    for side, ids in zip("ab", source_options, strict=True)
                ]
            )
        source_hits.append(item)
        pool = [
            {
                i
                for i, a in enumerate(bank)
                if a["turn"] in groups[k]
                and any(compatible(stamp[:3], dates[k]) for stamp in a["dates"])
            }
            for k in (0, 1)
        ]
        opts = [g.intersection(l) for g, l in zip(pool, lists, strict=True)]
        unique = [{i for i in g if len(bank[i]["dates"]) == 1} for g in opts]
        complete = [{i for i in g if bank[i]["dates"][0][0]} for g in unique]
        allowed = [
            {i for i in g if check(bank[i], t) == "accepted"}
            for g, t in zip(complete, targets, strict=True)
        ]
        row = {
            "name": n,
            "joint": previous[n],
            "pool": paired(*pool),
            "shortlist": paired(*opts),
            "single": paired(*unique),
            "full": paired(*complete),
            "eligible": paired(*allowed),
        }
        for arm in ARMS:
            r = decisions[n, arm]
            picked = [{int(r[k]) - 1} & g for k, g in zip("ab", opts, strict=True)]
            row[arm] = paired(*picked)
            row[arm + "_sides"] = sum(map(len, picked))
            row[arm + "_allowed"] = int(bool(row[arm]) and r["strict"] != "U")
        if not all(g & turns[n] for g in groups):
            loss = "turn"
        elif not all(dates):
            loss = "reference"
        elif not all(pool):
            loss = "day"
        elif not row["pool"]:
            loss = "same_span"
        else:
            loss = next(
                (
                    k
                    for k in ("shortlist", "single", "full", "eligible", "qwen_allowed")
                    if not row[k]
                ),
                "accepted",
            )
        donor = ""
        if loss == "full":
            years = {tuple(d[1:3]) for a in bank for d in a["dates"] if d[0]}
            available = [
                {j for j in side if tuple(bank[j]["dates"][0][1:3]) in years}
                for side in unique
            ]
            donor = paired(*available)
        audit.append({"name": n, "loss": loss, "month_day_elsewhere": donor})
        rows.append(row)
    assert len(rows) == len(previous) == 195
    save(lab / "source-hits.csv", source_hits)
    save(lab / "loss.csv", audit)
    save(lab / "hits.csv", rows)
    save(
        lab / "retrieval.csv",
        [{k: sum(r[k] for r in rows) for k in rows[0] if k != "name"}],
    )
    save(
        lab / "retrieval-pairs.csv",
        [
            {
                "before": arm,
                "after": "qwen",
                **interval(
                    {r["name"]: r[arm] for r in rows},
                    {r["name"]: r["qwen"] for r in rows},
                ),
            }
            for arm in ("first", "joint")
        ],
    )
    return {r["name"]: r for r in rows}


def score(s, notes, lab, overlay, study="temporal-assertion-choice"):
    seal = notes / study / "seal.csv"
    for r in csv_rows(seal):
        assert sha(lab / r["file"]) == r["sha256"]
    parity(lab)
    decisions = {(r["name"], r["arm"]): r for r in csv_rows(lab / "decisions.csv")}
    hits = retrieval(s, notes, lab, decisions)
    prior = notes / "temporal-source-witness"
    assert sha(prior / "answers.csv") == next(
        r["sha256"] for r in csv_rows(prior / "seal.csv") if r["file"] == "answers.csv"
    )
    answers = {
        r["name"]: {
            "joint": r["calendar"],
            "witness": r["strict"],
            **{
                a + "_" + k: decisions[r["name"], a][k]
                for a in ARMS
                for k in ("calendar", "strict")
            },
        }
        for r in csv_rows(prior / "answers.csv")
    }
    totals = []
    results = []
    paired_rows = []
    for view, root in (
        ("original", s / "beam-full-2026-12-17/data"),
        ("corrected-v1", overlay),
    ):
        for mode, parse, count in (("expanded", expanded, 150), ("strict", days, 121)):
            group = []
            for n, outputs in answers.items():
                scope, num = n.rsplit("-", 1)
                text = load(root / scope / "rubrics.json")["temporal_reasoning"][
                    int(num) - 1
                ]["rubric"][0]
                target = parse(text)
                if target is None:
                    continue
                group.append(
                    {
                        "view": view,
                        "mode": mode,
                        "name": n,
                        **{a: outcome(v, target) for a, v in outputs.items()},
                    }
                )
            assert len(group) == count
            results.extend(group)
            for a in next(iter(answers.values())):
                c = Counter(x[a] for x in group)
                hit = a.split("_")[0] if a != "witness" else "joint"
                totals.append(
                    {
                        "view": view,
                        "mode": mode,
                        "arm": a,
                        "n": count,
                        "right": c["right"],
                        "wrong": c["wrong"],
                        "withheld": c["withheld"],
                        "matched_right": sum(
                            x[a] == "right" and hits.get(x["name"], {}).get(hit, 0)
                            for x in group
                        ),
                        "matched_wrong": sum(
                            x[a] == "wrong" and hits.get(x["name"], {}).get(hit, 0)
                            for x in group
                        ),
                    }
                )
            for before in ("first_strict", "witness", "joint"):
                for metric in ("right", "wrong"):
                    z = interval(
                        *[
                            {x["name"]: int(x[k] == metric) for x in group}
                            for k in (before, "qwen_strict")
                        ]
                    )
                    paired_rows.append(
                        {
                            "view": view,
                            "mode": mode,
                            "before": before,
                            "metric": metric,
                            "gained": z["wins"],
                            "lost": z["losses"],
                            "low_pp": z["low_pp"],
                            "high_pp": z["high_pp"],
                        }
                    )
    save(lab / "scores.csv", totals)
    save(lab / "outcomes.csv", results)
    save(lab / "paired.csv", paired_rows)
    controls = [
        {"cut": cut, **r}
        for cut in ("arrival", "final")
        for r in csv_rows(lab / "reports.csv")
    ]
    save(
        lab / "controls.csv",
        movement_counts(notes, controls, ["deterministic", "local", "qwen"]),
    )
    requests = csv_rows(lab / "choices.csv")
    sizes = []
    for panel, fiction in (("temporal", False), ("fiction", True)):
        subset = [r for r in requests if r["name"].startswith("r") == fiction]
        chars = Counter()
        tokens = Counter()
        for r in subset:
            chars[r["name"]] += int(r["chars"])
            tokens[r["name"]] += int(r["tokens"])
        assert max(chars.values()) <= 16000
        sizes.append(
            {
                "panel": panel,
                "n": len(chars),
                "calls": len(subset),
                "invalid": sum(r["choice"] == "invalid" for r in subset),
                "mean_chars": round(mean(chars.values()), 1),
                "max_chars": max(chars.values()),
                "mean_tokens": round(mean(tokens.values()), 1),
                "max_tokens": max(tokens.values()),
            }
        )
    save(lab / "sizes.csv", sizes)
    reasons = []
    for r in results:
        if r["view"] != "original" or r["mode"] != "expanded":
            continue
        result = {"name": r["name"]}
        for arm in ARMS:
            d = decisions[r["name"], arm]
            failed = {d["left"], d["right"]}
            if int(d["collision"]):
                failed.add("collision")
            reason = next(
                (
                    k
                    for k in (
                        "absent",
                        "collision",
                        "multiple",
                        "year",
                        "uncertain",
                        "role",
                    )
                    if k in failed
                ),
                "accepted",
            )
            assert (reason == "accepted") == (d["strict"] != "U")
            result[arm] = reason
        reasons.append(result)
    save(lab / "reasons.csv", reasons)


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
