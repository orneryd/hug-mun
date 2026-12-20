"""Score sealed entity choices and independent report assignments."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from attach_score import compatible, reference
from clauses import csv_rows
from competing_audit import interval
from contradiction_trial import ARMS, records
from hint_duration import days
from measure import save, sha
from neighbor_trial import proof
from qualified_follow import expanded
from reader import load
from resolve_audit import labels


def dispatch(s, notes, out):
    clocks = {
        r["id"]: int(r["minute"]) < 0 or not r["place"]
        for r in csv_rows(
            s / "temporal-specialists-v1/police/full/output/checked-timeline.csv"
        )
    }
    sightings = list(csv_rows(out / "sightings.csv"))
    cases = [
        [
            r["arm"] != "plate" and clocks[r["report"]],
            list(map(int, r["options"].split())),
        ]
        for r in sightings
    ]
    assert len(cases) == 160 and proof("ReportChoice", cases) == [
        int(r["answer"]) for r in sightings
    ]
    print(len(cases), "fictional decisions matched Lean", flush=True)
    keys = {r["id"]: r for r in csv_rows(notes / "temporal-agreement/routes-key.csv")}
    counts = defaultdict(Counter)
    for r in sightings:
        k = keys[r["report"]]
        if k["origin"] != k["id"]:
            continue
        c = counts[r["cut"], r["arm"]]
        c["reports"] += 1
        if r["answer"] != "0":
            c["correct" if "v" + r["answer"] == k["entity"] else "wrong"] += 1
        else:
            c[r["reason"]] += 1
            c["withheld"] += 1
    fields = [
        "reports",
        "correct",
        "wrong",
        "withheld",
        "ambiguous",
        "conflict",
        "unknown",
    ]
    assert len(counts) == 8 and all(c["reports"] == 18 for c in counts.values())
    save(
        out / "dispatch.csv",
        [
            {"cut": cut, "arm": a, **{f: c[f] for f in fields}}
            for (cut, a), c in counts.items()
        ],
    )


def calendar(out, roots, metrics, contexts):
    totals = defaultdict(Counter)
    for r in csv_rows(out / "predictions.csv"):
        n, a = r["name"], r["arm"]
        assert contexts[n] == r["context"]
        scope, num = n.rsplit("-", 1)
        for view, root in roots.items():
            text = load(root / scope / "rubrics.json")["temporal_reasoning"][
                int(num) - 1
            ]["rubric"][0]
            for mode, parser in [("strict", days), ("expanded", expanded)]:
                c = totals[a, view, mode]
                val = parser(text)
                sent = bool(r["days"])
                c["panel"] += 1
                c["outside"] += val is None and sent
                if val is None:
                    continue
                c["labels"] += 1
                ok = sent and int(r["days"]) == val
                c["right"] += ok
                c["supported"] += bool(ok and metrics[a, "day_pair"].get(n))
                c["wrong"] += sent and not ok
                c["withheld"] += not sent
    assert len(totals) == 16 and all(
        c["panel"] == 200 and c["labels"] == (121 if m == "strict" else 150)
        for (_, _, m), c in totals.items()
    )
    save(
        out / "calendar.csv",
        [{"arm": a, "view": v, "mode": m, **c} for (a, v, m), c in totals.items()],
    )


def score(s, notes, lab, prior):
    out = lab / "output"
    assert sha(out / "frozen.csv") == sha(
        notes / "temporal-contradiction/results/frozen.csv"
    )
    for row in csv_rows(out / "frozen.csv"):
        assert sha(out / row["file"]) == row["sha256"]
    dispatch(s, notes, out)
    b = s / "beam-full-2026-12-17"
    targets = {n: (g, reference(q)) for n, q, _, g in labels(b) if g}
    partial = {
        r["name"]
        for r in csv_rows(notes / "temporal-fact-times/results/pairs.csv")
        if r["both_years"] == "0"
    }
    assert len(targets) == 195 and len(partial) == 19
    rows = {
        (r["name"], r["arm"], r["side"]): r for r in csv_rows(out / "selections.csv")
    }
    metrics = defaultdict(dict)
    counts = defaultdict(Counter)
    veto = defaultdict(Counter)
    contexts = {}
    changes = []
    for n, _, context, _, bank in records(s, notes, prior):
        contexts[n] = context
        if n not in targets:
            continue
        g, pts = targets[n]

        def measure(uid, i, bank=bank, g=g, pts=pts):
            w = bank.get(uid // 2)
            source = bool(w and w.turn in g[i])
            valid = bool(
                source
                and compatible([w.src["year"], *divmod(w.src["day"], 100)], pts[i])
            )
            return int(source), int(valid)

        for arm in ARMS:
            for i, k in enumerate("ab"):
                row = rows[n, arm, k]
                old, uid, x, y = [
                    int(row[f]) for f in ("old", "uid", "open_old", "open_uid")
                ]
                assert int(row["turn"]) == (bank[uid // 2].turn if uid else 0)
                source, day = measure(uid, i)
                before = measure(old, i)[1]
                if x and x != y:
                    category = ["wrong_to_wrong", "repair", "loss", "right_to_right"][
                        2 * measure(x, i)[1] + measure(y, i)[1]
                    ]
                    v = veto[arm, category]
                    v["changes"] += 1
                    v["blocked"] += bool(row["open_conflicts"])
                    v["incumbent_conflicts"] += bool(row["conflicts"] and x == old)
                for key, value in (("day", day), ("source", source)):
                    metrics[arm, key][n + k] = value
                    if i:
                        metrics[arm, key + "_pair"][n] = (
                            value * metrics[arm, key][n + "a"]
                        )
                if uid != old:
                    assert old and row["conflicts"] and not int(row["locked"])
                    changes.append(
                        {
                            "name": n,
                            "side": k,
                            "arm": arm,
                            "old": old,
                            "new": uid,
                            "conflicts": row["conflicts"],
                            "old_day": before,
                            "new_day": day,
                            "old_source": measure(old, i)[0],
                            "new_source": source,
                        }
                    )
                for group in ("all", "partial" if n in partial else "remaining"):
                    c = counts[arm, group]
                    c["endpoints"] += 1
                    c["selected"] += bool(uid)
                    c["sources"] += source
                    c["days"] += day
                    c["verified"] += int(row["verified"])
                    c["flagged"] += bool(row["conflicts"])
                    if i:
                        c["source_pairs"] += metrics[arm, "source_pair"][n]
                        c["day_pairs"] += metrics[arm, "day_pair"][n]
                    if uid != old:
                        c["lost"] += before and not day
                        c["removed_unmatched"] += not before
                        c["withdrew"] += not uid
                        c["correct_replacement"] += day
                        c["unmatched_replacement"] += bool(uid and not day)
    cols = [
        "endpoints",
        "selected",
        "sources",
        "days",
        "source_pairs",
        "day_pairs",
        "verified",
        "flagged",
        "lost",
        "removed_unmatched",
        "withdrew",
        "correct_replacement",
        "unmatched_replacement",
    ]
    assert [counts["guard", "all"][f] for f in cols[:7]] == [
        390,
        262,
        131,
        117,
        36,
        33,
        9,
    ]
    save(
        out / "summary.csv",
        [
            {"arm": a, "split": g, **{f: c[f] for f in cols}}
            for (a, g), c in counts.items()
        ],
    )
    save(out / "changes.csv", changes)
    save(
        out / "veto.csv", [{"arm": a, "outcome": k, **c} for (a, k), c in veto.items()]
    )
    save(
        out / "paired.csv",
        [
            {
                "from": "guard",
                "to": a,
                "outcome": k,
                **interval(metrics["guard", k], metrics[a, k]),
            }
            for a in ARMS
            if a != "guard"
            for k in ("day", "source", "day_pair", "source_pair")
        ],
    )
    roots = {
        "original": b / "data",
        "corrected-v1": prior / "prior/prior/prior/prior/prior/prior/corrected",
    }
    calendar(out, roots, metrics, contexts)


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
