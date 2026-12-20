"""Score only after reproducing the archived prediction hashes."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from claim_links_score import first, score
from clauses import csv_rows
from competing_audit import interval
from measure import save
from precision_trial import ARMS


def dispatch(notes, out):
    refs = {r["id"]: r for r in csv_rows(notes / "temporal-agreement/routes-key.csv")}
    counts = defaultdict(Counter)
    old = {
        (r["report"], r["cut"]): r
        for r in csv_rows(out / "sightings.csv")
        if r["arm"] == "fresh"
    }
    for r in csv_rows(out / "routes.csv"):
        k = refs[r["report"]]
        if k["origin"] != k["id"]:
            continue
        base = old[r["report"], r["cut"]]
        c = counts[r["arm"], r["cut"]]
        c["n"] += 1
        c["withheld"] += r["answer"] == "0"
        right = "v" + r["answer"] == k["entity"]
        was = "v" + base["answer"] == k["entity"]
        c["wins"] += right and not was
        c["losses"] += was and not right
        c["correct" if right else "wrong" if int(r["answer"]) else r["reason"]] += 1
    assert len(counts) == 12 and all(c["n"] == 18 for c in counts.values())
    cols = [
        "n",
        "correct",
        "wrong",
        "ambiguous",
        "conflict",
        "unknown",
        "withheld",
        "wins",
        "losses",
    ]
    save(
        out / "routes-summary.csv",
        [
            {"arm": a, "cut": k, **{f: c[f] for f in cols}}
            for (a, k), c in counts.items()
        ],
    )


class Evaluation:
    study = "temporal-precision"
    arms = ARMS

    @staticmethod
    def diagnostics(s, notes, lab, prior, decisions, metrics):
        out = lab / "output"
        dispatch(notes, out)
        scores = defaultdict(dict)
        positions = csv_rows(out / "positions.csv")
        index = {(r["name"], r["side"], r["arm"]): r for r in positions}
        changed = []
        for p in positions:
            n, k, a = p["name"], p["side"], p["arm"]
            key = n + k
            if key not in metrics[a, "day"]:
                continue
            day = metrics[a, "day"][key]
            r = decisions[n, a, k]
            for f in ("event", "exact", "nearby", "named", "approximate"):
                scores[a, f][key] = int(p[f])
            for f in ("event", "exact"):
                scores[a, f + "_source_day"][key] = int(p[f]) * day
            scores[a, "requested"][key] = int(r["wanted"] in r["eligible"].split())
            scores[a, "requested_source_day"][key] = scores[a, "requested"][key] * day
            scores[a, "requested_event"][key] = int(p["event"]) * int(
                r["wanted"] == "1"
            )
            if a not in ("split", "both"):
                continue
            b = "prior" if a == "both" else "boundary"
            before = index[n, k, b]
            if (
                any(p[v] != before[v] for v in ("event", "exact"))
                or decisions[n, b, k]["eligible"] != r["eligible"]
            ):
                changed.append(
                    {
                        "name": n,
                        "side": k,
                        "arm": a,
                        "match": day,
                        "wanted": r["wanted"],
                        "event_before": before["event"],
                        "event_after": p["event"],
                        "date_before": before["exact"],
                        "date_after": p["exact"],
                        "role_before": decisions[n, b, k]["eligible"],
                        "role_after": r["eligible"],
                        "gate": first(r),
                    }
                )
        save(out / "changes.csv", changed)
        comparisons = []
        for a, b in [("split", "boundary"), ("both", "prior"), ("both", "split")]:
            for arm, f in scores:
                if arm != a:
                    continue
                before = scores[b, f]
                after = scores[a, f]
                assert len(before) == len(after) == 390
                comparisons.append(
                    {
                        "arm": a,
                        "baseline": b,
                        "measure": f,
                        "before": sum(before.values()),
                        "after": sum(after.values()),
                        **interval(before, after),
                    }
                )
        save(out / "comparison.csv", comparisons)


if __name__ == "__main__":
    s, notes, lab, prior = map(Path, sys.argv[1:])
    score(s, notes, lab, prior / "prior/prior", experiment=Evaluation())
