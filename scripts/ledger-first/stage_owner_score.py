"""Open reference data only after the full prediction manifest matches."""

import sys
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

from attach_score import compatible, reference
from claim_links_score import score
from clauses import csv_rows
from contradiction_trial import records
from measure import save
from resolve_audit import labels
from stage_owner import CASES
from stage_owner_trial import ARMS

# The stable object, not its current owner, is the target throughout.
ANSWER = {
    "distinct": 2,
    "other-only": 0,
    "same": 2,
    "shared-known": 2,
    "shared-hidden": 2,
    "transfer": 2,
    "repeated": 0,
    "plan": 0,
    "cancel": 0,
    "unclear": 2,
}


def bikes(out):
    groups = defaultdict(Counter)
    for r in csv_rows(out / "bikes.csv"):
        name = r["case"]
        events = CASES[name]
        c = groups[r["form"], r["arm"]]
        c["histories"] += 1
        for i, j in combinations(range(len(events)), 2):
            same = (
                name not in ("distinct", "other-only") or events[i][0] == events[j][0]
            )
            associated = f"{i + 1}-{j + 1}" in r["pairs"].split()
            c["same" if same else "different"] += 1
            c["split"] += same and not associated
            c["merge"] += not same and associated
        value = int(r["answer"])
        expected = ANSWER[name]
        c["answerable"] += bool(expected)
        c["right_date"] += bool(value and expected == value)
        c["wrong_date"] += bool(value and expected != value)
        c["wrong_asset"] += bool(
            value
            and name in ("distinct", "other-only")
            and events[value - 1][0] == "jo"
        )
        c["false_completion"] += bool(
            value and name in ("plan", "cancel", "other-only")
        )
        c["right_abstention"] += not value and not expected
        c["missed"] += bool(expected and not value)
    assert len(groups) == 8 and all(c["histories"] == 10 for c in groups.values())
    save(
        out / "bike-scores.csv",
        [dict(form=f, arm=a, **c) for (f, a), c in groups.items()],
    )


def observations(notes, out):
    keys = {r["id"]: r for r in csv_rows(notes / "temporal-agreement/routes-key.csv")}
    counts = defaultdict(Counter)
    for policy in ("distinct", "reporter"):
        for r in csv_rows(out / (policy + ".csv")):
            if r["view"] != "original":
                continue
            key = keys[r["report"]]
            if key["origin"] != key["id"]:
                continue
            c = counts[r["cut"], policy]
            c["n"] += 1
            c["withheld"] += r["answer"] == "0"
            c["peers"] += bool(r["peers"])
            c[
                "correct"
                if key["entity"] == "v" + r["answer"]
                else "wrong"
                if int(r["answer"])
                else r["reason"]
            ] += 1
    assert len(counts) == 4 and all(c["n"] == 18 for c in counts.values())
    cols = (
        "n",
        "peers",
        "correct",
        "wrong",
        "ambiguous",
        "conflict",
        "unknown",
        "withheld",
    )
    save(
        out / "reports.csv",
        [dict(cut=t, arm=a, **{k: c[k] for k in cols}) for (t, a), c in counts.items()],
    )


def alternatives(s, notes, prior, out):
    # This is a post-selection source diagnostic. Never feed these choices to
    # the query, or use reference labels to pick between competing claims.
    wanted = defaultdict(list)
    for r in csv_rows(out / "scopes.csv"):
        if r["alternative"] == "1":
            wanted[r["name"]].append(r)
    gold = {
        name: (g, reference(q))
        for name, q, _, g in labels(s / "beam-full-2026-12-17")
        if g
    }
    results = {arm: Counter() for arm in ARMS[1:]}
    for name, _, _, _, bank in records(s, notes, prior / "prior/prior"):
        for row in wanted.pop(name, []):
            c = results[row["arm"]]
            c["n"] += 1
            if name not in gold:
                continue
            g, dates = gold[name]
            i = "ab".index(row["side"])
            w = bank[int(row["pick"])]
            c["mapped"] += 1
            c["source"] += w.turn in g[i]
            match = w.turn in g[i] and compatible(
                [w.src["year"], *divmod(w.src["day"], 100)], dates[i]
            )
            c["day"] += bool(match)
            c["full_match"] += bool(match and w.src["year"] and w.src["day"])
    assert not wanted
    save(
        out / "alternatives.csv",
        [
            dict(
                arm=a,
                **{k: c[k] for k in ("n", "mapped", "source", "day", "full_match")},
            )
            for a, c in results.items()
        ],
    )


class Evaluation:
    study = "temporal-stage-owner"
    arms = ARMS

    @staticmethod
    def diagnostics(s, notes, lab, prior, decisions, metrics):
        out = lab / "output"
        alternatives(s, notes, prior, out)
        bikes(out)
        observations(notes, out)
        totals = defaultdict(Counter)
        for r in csv_rows(out / "scopes.csv"):
            arm = r["arm"]
            n, k = r["name"], r["side"]
            c = totals[arm]
            c["panel"] += 1
            c["options"] += bool(int(r["options"]))
            c["question_anchor"] += int(r["q_owner"])
            c["source_anchor"] += bool(int(r["anchored"]))
            c["both_anchors"] += bool(int(r["q_owner"]) and int(r["anchored"]))
            c["different_owner"] += bool(int(r["conflicting"]))
            c["pick"] += bool(int(r["pick"]))
            c["alternative"] += int(r["alternative"])
            if r["ambiguous"] != "1":
                continue
            c["ambiguous"] += 1
            c["opened"] += int(r["opened"])
            c["other_pick"] += int(r["alternative"])
            c["verified"] += int(decisions[n, arm, k]["verified"])
            c["matches"] += metrics[arm, "checked_day"][n + k]
            c["prior_verified"] += int(decisions[n, "prior", k]["verified"])
            c["prior_matches"] += metrics["prior", "checked_day"][n + k]
        assert len(totals) == 3 and all(
            c["ambiguous"] == 17 and c["panel"] == 400 for c in totals.values()
        )
        save(out / "availability.csv", [dict(arm=a, **c) for a, c in totals.items()])


if __name__ == "__main__":
    s, notes, lab, prior = map(Path, sys.argv[1:])
    score(s, notes, lab, prior / "prior/prior/prior/prior", experiment=Evaluation())
