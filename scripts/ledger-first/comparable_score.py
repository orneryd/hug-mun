"""Read labels only after matching the sealed comparison hashes."""

import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

from attach_score import compatible, reference
from clauses import csv_rows
from comparable_trial import ARMS
from competing_audit import interval
from contradiction_score import calendar
from contradiction_trial import records
from measure import save, sha
from resolve_audit import labels


def police(notes, out):
    keys = {r["id"]: r for r in csv_rows(notes / "temporal-agreement/routes-key.csv")}
    counts = defaultdict(Counter)
    for r in csv_rows(out / "sightings.csv"):
        k = keys[r["report"]]
        if k["id"] != k["origin"]:
            continue
        c = counts[r["arm"], r["cut"]]
        c["n"] += 1
        if int(r["answer"]):
            c["correct" if "v" + r["answer"] == k["entity"] else "wrong"] += 1
        else:
            c[r["reason"]] += 1
            c["withheld"] += 1
    assert len(counts) == 6 and all(c["n"] == 18 for c in counts.values())
    cols = ["n", "correct", "wrong", "ambiguous", "conflict", "unknown", "withheld"]
    save(
        out / "dispatch.csv",
        [
            {"arm": arm, "cut": cut, **{f: c[f] for f in cols}}
            for (arm, cut), c in counts.items()
        ],
    )


def add_profile(c, r, prefix):
    comp = set(r[prefix + "comparable"].split()) - {"actor"}
    act = int(r[prefix + "action"])
    c["n"] += 1
    c["comparable"] += bool(comp)
    c["action"] += act
    c["joint"] += bool(comp and act)
    c["theme"] += "theme" in comp
    c["theme_overlap"] += "theme" in r[prefix + "agree"].split()
    c["veto"] += int(r[prefix + "veto"])
    c["support"] += int(r[prefix + "support"])


def score(s, notes, lab, prior):
    out = lab / "output"
    assert sha(out / "frozen.csv") == sha(
        notes / "temporal-comparable/results/frozen.csv"
    )
    for r in csv_rows(out / "frozen.csv"):
        assert sha(out / r["file"]) == r["sha256"]
    police(notes, out)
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
    evidence = {(r["name"], r["side"]): r for r in csv_rows(out / "evidence.csv")}
    metrics = defaultdict(dict)
    totals = defaultdict(Counter)
    profile = defaultdict(Counter)
    changes = []
    contexts = {}
    for n, _, context, _, bank in records(s, notes, prior / "prior"):
        contexts[n] = context
        if n not in targets:
            continue
        g, pts = targets[n]

        def measure(uid, i, bank=bank, g=g, pts=pts):
            w = bank.get(uid // 2)
            source = bool(w and w.turn in g[i])
            day = bool(
                source
                and compatible([w.src["year"], *divmod(w.src["day"], 100)], pts[i])
            )
            return int(source), int(day)

        for arm in ARMS:
            for i, k in enumerate("ab"):
                r = rows[n, arm, k]
                old, uid = int(r["old"]), int(r["uid"])
                assert int(r["turn"]) == (bank[uid // 2].turn if uid else 0)
                src, day = measure(uid, i)
                before = measure(old, i)[1]
                e = evidence[n, k]
                if arm == "guard":
                    assert old == uid
                    if old:
                        add_profile(profile["guard"], e, "")
                    x, y = int(e["open_old"]), int(e["open_uid"])
                    if x and x != y:
                        category = ["unmatched", "repair", "loss", "both_matched"][
                            2 * measure(x, i)[1] + measure(y, i)[1]
                        ]
                        add_profile(profile[category], e, "open_")
                for key, value in (("day", day), ("source", src)):
                    metrics[arm, key][n + k] = value
                    if i:
                        metrics[arm, key + "_pair"][n] = (
                            value * metrics[arm, key][n + "a"]
                        )
                if old != uid:
                    assert not int(r["locked"]) and (not old or int(e["veto"]))
                    assert not uid or r["survivors"] == str(uid)
                    changes.append(
                        {
                            "name": n,
                            "side": k,
                            "arm": arm,
                            "old": old,
                            "new": uid,
                            "old_day": before,
                            "new_day": day,
                            "verified": r["verified"],
                        }
                    )
                for split in ("all", "partial" if n in partial else "remaining"):
                    c = totals[arm, split]
                    c["n"] += 1
                    c["selected"] += bool(uid)
                    c["sources"] += src
                    c["days"] += day
                    c["verified"] += int(r["verified"])
                    if i:
                        c["source_pairs"] += metrics[arm, "source_pair"][n]
                        c["day_pairs"] += metrics[arm, "day_pair"][n]
                    if old != uid:
                        c["lost"] += before and not day
                        if old:
                            c[
                                "withdrawn"
                                if not uid
                                else "repair"
                                if day
                                else "unmatched_replacement"
                            ] += 1
                        else:
                            c["matched_fill" if day else "unmatched_fill"] += 1
    cols = [
        "n",
        "selected",
        "sources",
        "days",
        "source_pairs",
        "day_pairs",
        "verified",
        "lost",
        "withdrawn",
        "repair",
        "unmatched_replacement",
        "matched_fill",
        "unmatched_fill",
    ]
    assert [totals["guard", "all"][f] for f in cols[:7]] == [
        390,
        262,
        131,
        117,
        36,
        33,
        9,
    ]
    assert [profile[g]["n"] for g in ("guard", "loss", "repair", "unmatched")] == [
        262,
        19,
        5,
        26,
    ]
    save(out / "profile.csv", [{"group": g, **c} for g, c in profile.items()])
    save(
        out / "summary.csv",
        [
            {"arm": a, "split": g, **{f: c[f] for f in cols}}
            for (a, g), c in totals.items()
        ],
    )
    with (out / "changes.csv").open("w") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "name",
                "side",
                "arm",
                "old",
                "new",
                "old_day",
                "new_day",
                "verified",
            ],
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(changes)
    save(
        out / "paired.csv",
        [
            {
                "from": "guard",
                "to": a,
                "outcome": k,
                **interval(metrics["guard", k], metrics[a, k]),
            }
            for a in ARMS[1:]
            for k in ("day", "source", "day_pair", "source_pair")
        ],
    )
    calendar(
        out,
        {
            "original": b / "data",
            "corrected-v1": prior
            / "prior/prior/prior/prior/prior/prior/prior/corrected",
        },
        metrics,
        contexts,
    )


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
