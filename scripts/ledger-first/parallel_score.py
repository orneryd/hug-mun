"""Only this stage may inspect references. Both rubric views share predictions."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from attach_score import compatible, reference
from axes_trial import excerpt
from clauses import csv_rows
from competing_audit import interval
from field_retain import mentions
from hint_duration import days
from measure import save, sha
from parallel_search import ARMS, passage
from reader import digest, load
from resolve_audit import labels


def report(gn, out):
    key = {r["id"]: r for r in csv_rows(gn / "routes-key.csv")}
    tally = defaultdict(Counter)
    for r in csv_rows(out / "vehicles.csv"):
        t = key[r["report"]]
        if t["origin"] != r["report"]:
            continue
        c = tally[r["arm"], r["cut"]]
        pool = r["pool"].split()
        c["retrieved"] += t["entity"] in pool
        c["first"] += pool[:1] == [t["entity"]]
        c["slots"] += len(pool)
        c["reports"] += 1
        if r["answer"]:
            c["correct" if r["answer"] == t["entity"] else "wrong"] += 1
        else:
            c["abstain"] += 1
            c[r["reason"]] += 1
    assert len(tally) == 6 and all(x["reports"] == 18 for x in tally.values())
    save(
        out / "dispatch.csv",
        [
            {
                "arm": a,
                "cut": b,
                **{
                    k: c[k]
                    for k in [
                        "reports",
                        "slots",
                        "first",
                        "retrieved",
                        "correct",
                        "wrong",
                        "abstain",
                        "ambiguous",
                        "conflict",
                        "unknown",
                        "mismatch",
                    ]
                },
            }
            for (a, b), c in tally.items()
        ],
    )


def hit(visible, groups, points):
    present = []
    dated = []
    for group, date in zip(groups, points, strict=True):
        turns = group & visible.keys()
        present.append(int(bool(turns)))
        dated.append(
            int(
                any(
                    compatible([y, m, d], date)
                    for t in turns
                    for _, _, m, d, y in mentions(visible[t])
                )
            )
        )
    return {
        "a": present[0],
        "b": present[1],
        "both": int(all(present)),
        "sources": sum(present),
        "date_hits": sum(dated),
        "both_dates": int(all(dated)),
    }


def run(s, notes, base, out):
    for row in csv_rows(out / "frozen.csv"):
        assert sha(out / row["file"]) == row["sha256"]
    report(notes / "temporal-agreement", out)
    b = s / "beam-full-2026-12-17"
    prior = load(s / "temporal-independent-v1/split/packets.json")
    old = Counter()
    for r in csv_rows(notes / "temporal-actions/results/rank.csv"):
        old[r["name"]] += int(r["pool"]) > 0
    targets = {
        name: (groups, reference(q)) for name, q, _, groups in labels(b) if groups
    }
    assert len(targets) == 195
    results = {}
    totals = defaultdict(Counter)
    calendar = defaultdict(Counter)
    scope = None
    for r, p in zip(
        csv_rows(out / "retrieval.csv"), csv_rows(out / "predictions.csv"), strict=True
    ):
        name, arm = r["name"], r["arm"]
        assert (name, arm) == (p["name"], p["arm"])
        key, num = name.rsplit("-", 1)
        if scope != key:
            scope = key
            raw = dict(load(s / "ledger-first-2026-12-17/inputs" / (key + ".json")))
        visible = {int(t): passage(raw[int(t)]) for t in r["turns"].split()}
        assert digest(list(visible.values())) == r["context"]
        c = totals[arm]
        c["panel"] += 1
        c["chars"] += int(r["chars"])
        c["max_chars"] = max(c["max_chars"], int(r["chars"]))
        c["turns"] += len(visible)
        c["accepted"] += sum(int(p[x]) != 0 for x in "ab")
        c["issued"] += bool(p["days"])
        if name in targets:
            groups, points = targets[name]
            results[arm, name] = hit(visible, groups, points)
            c["correct_source"] += sum(
                int(p[x]) in g for x, g in zip("ab", groups, strict=True)
            )
            c["mapped_accept"] += sum(int(p[x]) != 0 for x in "ab")
            if arm == "whole":
                past = prior[name]
                results["historical", name] = hit(
                    {t: excerpt(past["evidence"], t) for t in past["ids"]},
                    groups,
                    points,
                )
        for version, root in (
            ("original", b / "data"),
            ("corrected-v1", base / "corrected"),
        ):
            target = days(
                load(root / key / "rubrics.json")["temporal_reasoning"][int(num) - 1][
                    "rubric"
                ][0]
            )
            v = calendar[arm, version]
            v["panel"] += 1
            if target is None:
                continue
            v["labels"] += 1
            if p["days"]:
                v["issued"] += 1
                match = int(p["days"]) == target
                v["equal" if match else "wrong"] += 1
                v["both_sources_equal"] += bool(
                    match
                    and name in targets
                    and all(
                        int(p[x]) in g
                        for x, g in zip("ab", targets[name][0], strict=True)
                    )
                )
            else:
                v["abstained"] += 1
    assert len(results) == 975 and sum(x["panel"] for x in totals.values()) == 800
    save(
        out / "evidence.csv",
        [
            {"arm": arm, "name": name, "prior_sides": old[name], **v}
            for (arm, name), v in results.items()
        ],
    )
    save(out / "budget.csv", [{"arm": a, **dict(c)} for a, c in totals.items()])
    save(
        out / "calendar.csv",
        [
            {
                "arm": a,
                "view": v,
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
            for (a, v), c in calendar.items()
        ],
    )
    summary = []
    contrasts = []
    for prior_sides in ("all", 0, 1, 2):
        names = [k for k in targets if prior_sides == "all" or old[k] == prior_sides]
        if not names:
            continue
        for arm in (*ARMS, "historical"):
            c = Counter()
            for k in names:
                c.update(results[arm, k])
            summary.append(
                {
                    "prior_sides": prior_sides,
                    "arm": arm,
                    "mapped": len(names),
                    **dict(c),
                }
            )
    for control, arm in (
        ("whole", "parallel"),
        ("whole", "split"),
        ("split", "parallel"),
        ("spans", "parallel"),
        ("historical", "parallel"),
    ):
        for metric in ("both", "both_dates"):
            a, b = [{k: results[t, k][metric] for k in targets} for t in (control, arm)]
            contrasts.append(
                {
                    "control": control,
                    "arm": arm,
                    "metric": metric,
                    "delta_pp": round(
                        100 * (sum(b.values()) - sum(a.values())) / len(a), 2
                    ),
                    **interval(a, b),
                }
            )
    save(out / "summary.csv", summary)
    save(out / "paired.csv", contrasts)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
