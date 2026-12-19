"""Read reference labels only after the retrieval, assertions and decisions freeze."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from attach_score import compatible, reference
from clauses import csv_rows
from competing_audit import interval
from group_dispatch import TOKENS
from hint_duration import days
from measure import save, sha
from reader import load
from reconstruct_trial import ARMS
from resolve_audit import labels


def controls(notes, out):
    controls = csv_rows(notes / "temporal-reconstruction/controls.csv")
    claims = [r for r in csv_rows(out / "claims.csv") if r["panel"] == "control"]
    rows = []
    for i, r in enumerate(controls, 1):
        tokens = TOKENS.findall(r["text"])
        for arm, field in (("proposal", "proposed"), ("checked", "retained")):
            hits = [
                c
                for c in claims
                if int(c["uid"]) == i and c[field] == "1" and c["role"] == "1"
            ]
            correct = bool(
                r["verb"]
                and len(hits) == 1
                and tokens[int(hits[0]["action"]) - 1] == r["verb"]
            )
            rows.append(
                {
                    "id": r["id"],
                    "arm": arm,
                    "want": int(bool(r["verb"])),
                    "occurrence": int(bool(hits)),
                    "correct_action": int(correct),
                    "false_occurrence": int(bool(hits and not r["verb"])),
                }
            )
    save(out / "controls.csv", rows)
    keys = {x["id"]: x for x in csv_rows(notes / "temporal-agreement/routes-key.csv")}
    totals = defaultdict(Counter)
    for r in csv_rows(out / "vehicles.csv"):
        k = keys[r["report"]]
        if k["origin"] != r["report"]:
            continue
        c = totals[r["arm"], r["cut"]]
        c["reports"] += 1
        c["support"] += int(r["support"])
        if r["answer"]:
            c["correct" if r["answer"] == k["entity"] else "wrong"] += 1
        else:
            c["abstain"] += 1
            c[r["reason"]] += 1
    assert len(totals) == 6 and all(c["reports"] == 18 for c in totals.values())
    save(
        out / "dispatch.csv",
        [
            {
                "arm": a,
                "cut": t,
                **{
                    k: c[k]
                    for k in [
                        "reports",
                        "support",
                        "correct",
                        "wrong",
                        "abstain",
                        "ambiguous",
                        "unknown",
                        "conflict",
                        "mismatch",
                        "unsupported",
                    ]
                },
            }
            for (a, t), c in totals.items()
        ],
    )


def compatible_day(x, point):
    return compatible([int(x[k]) for k in ("year", "month", "day")], point)


def run(s, notes, lab):
    out = lab / "output"
    for item in csv_rows(out / "frozen.csv"):
        assert (
            sha((lab if item["file"] == "visible.csv" else out) / item["file"])
            == item["sha256"]
        )
    controls(notes, out)
    b = s / "beam-full-2026-12-17"
    target = {n: (groups, reference(q)) for n, q, _, groups in labels(b) if groups}
    prior = notes / "temporal-parallel/results"
    losses = {(r["name"], r["side"]) for r in csv_rows(prior / "rejections.csv")}
    assert len(losses) == 170
    pool = defaultdict(list)
    for x in csv_rows(lab / "visible.csv"):
        pool[x["name"], x["arm"]].append(x)
    summaries = defaultdict(Counter)
    rubric = defaultdict(Counter)
    detail = []
    matched = defaultdict(dict)
    for p in csv_rows(out / "predictions.csv"):
        name = p["name"]
        arm = p["arm"]
        c = summaries[arm]
        c["panel"] += 1
        c["issued"] += bool(p["days"])
        scope, num = name.rsplit("-", 1)
        pair = False
        if name in target:
            c["mapped"] += 1
            groups, dates = target[name]
            metrics = Counter()
            for side, g, point in zip("ab", groups, dates, strict=True):
                hits = [
                    x
                    for x in pool[name, arm]
                    if int(x["turn"]) in g and compatible_day(x, point)
                ]
                obs = [x for x in hits if x["observed"] == "1"]
                exact = [x for x in obs if x["full"] == "1"]
                rejected = (name, side) in losses
                accepted = int(p[side]) > 0
                source = int(p[side]) in g
                row = {
                    "name": name,
                    "side": side,
                    "arm": arm,
                    "rejected": int(rejected),
                    "retained": int(bool(hits)),
                    "observed": int(bool(obs)),
                    "full": int(bool(exact)),
                    "recovered": int(bool(hits and rejected)),
                    "accepted": int(accepted),
                    "source": int(source),
                    "wrong_source": int(accepted and not source),
                    "new_pick": int(bool(int(p[side + "_uid"]))),
                }
                detail.append(row)
                for k, v in row.items():
                    if isinstance(v, int):
                        metrics[k] += v
            pair = metrics["source"] == 2
            for k in ("retained", "observed", "full", "accepted", "source"):
                metrics["both_" + k] = int(metrics[k] == 2)
            c.update(metrics)
            matched[arm][name] = metrics
        for view, root in (
            ("original", b / "data"),
            ("corrected-v1", lab / "corrected"),
        ):
            t = days(
                load(root / scope / "rubrics.json")["temporal_reasoning"][int(num) - 1][
                    "rubric"
                ][0]
            )
            v = rubric[view, arm]
            v["panel"] += 1
            if t is None:
                continue
            v["labels"] += 1
            if p["days"]:
                v["issued"] += 1
                ok = t == int(p["days"])
                v["equal" if ok else "wrong"] += 1
                v["both_sources_equal"] += ok and pair
            else:
                v["abstained"] += 1
    assert len(detail) == 1170 and all(c["rejected"] == 170 for c in summaries.values())
    baseline = summaries["baseline"]
    assert (baseline["recovered"], baseline["accepted"], baseline["source"]) == (
        0,
        50,
        35,
    )
    save(out / "audit.csv", detail)
    save(out / "summary.csv", [{"arm": a, **dict(c)} for a, c in summaries.items()])
    save(
        out / "calendar.csv",
        [
            {
                "view": v,
                "arm": a,
                **{
                    k: c[k]
                    for k in [
                        "panel",
                        "labels",
                        "issued",
                        "equal",
                        "both_sources_equal",
                        "wrong",
                        "abstained",
                    ]
                },
            }
            for (v, a), c in rubric.items()
        ],
    )
    paired = []
    for arm in ARMS[1:]:
        for metric in ("retained", "both_retained", "source", "wrong_source"):
            before, after = [
                {k: r[metric] for k, r in matched[a].items()} for a in ("baseline", arm)
            ]
            paired.append(
                {"arm": arm, "per_question": metric, **interval(before, after)}
            )
    save(out / "paired.csv", paired)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
