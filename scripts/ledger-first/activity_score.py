"""Compare sealed stage decisions and retrieval-only matrices with reference data."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from activity_action import ARMS
from activity_fields import LABELS
from activity_vectors import METHODS
from attach_score import compatible, reference
from claim_links_score import first, score
from clauses import csv_rows
from competing_audit import interval
from contradiction_trial import records
from measure import save, sha
from resolve_audit import labels


def reports(notes, out):
    keys = {r["id"]: r for r in csv_rows(notes / "temporal-agreement/routes-key.csv")}
    totals = defaultdict(Counter)
    for policy in ("distinct", "exact-motion"):
        for r in csv_rows(out / (policy + ".csv")):
            if r["view"] != "original":
                continue
            key = keys[r["report"]]
            if key["id"] != key["origin"]:
                continue
            c = totals[r["cut"], policy]
            c["n"] += 1
            c["withheld"] += r["answer"] == "0"
            c[
                "correct"
                if key["entity"] == "v" + r["answer"]
                else "wrong"
                if int(r["answer"])
                else r["reason"]
            ] += 1
    cols = ("n", "correct", "wrong", "ambiguous", "conflict", "unknown", "withheld")
    assert len(totals) == 4 and all(c["n"] == 18 for c in totals.values())
    save(
        out / "reports.csv",
        [dict(cut=t, arm=a, **{k: c[k] for k in cols}) for (t, a), c in totals.items()],
    )
    refs = {"r01": 1, "r05": 2, "r08": 3, "r10": 3}
    predictions = {
        (r["report"], r["cut"]): r for r in csv_rows(out / "motion-rank.csv")
    }
    counts = defaultdict(Counter)
    for r in csv_rows(out / "maneuvers.csv"):
        rid, cut = r["report"], r["cut"]
        label = LABELS.index(r["label"]) + 1
        for a in ("broad", "exact", *METHODS):
            c = counts[cut, a]
            yes = bool(int(r[a])) if a in r else int(predictions[rid, cut][a]) == label
            gold = refs.get(rid) == label
            c["n"] += 1
            c["correct"] += gold and yes
            c["false"] += yes and not gold
            c["miss"] += gold and not yes
            c["absent"] += not gold and not yes
    assert all(c["n"] == 60 for c in counts.values())
    save(
        out / "motion-scores.csv",
        [dict(cut=t, arm=a, **c) for (t, a), c in counts.items()],
    )


class Evaluation:
    study = "temporal-activity-action"
    arms = ARMS

    @staticmethod
    def diagnostics(s, notes, lab, prior, decisions, metrics):
        out = lab / "output"
        reports(notes, out)
        totals = defaultdict(Counter)
        for r in csv_rows(out / "matches.csv"):
            n, k, a = r["name"], r["side"], r["arm"]
            if n + k not in metrics[a, "day"]:
                continue
            ok = metrics[a, "day"][n + k]
            c = totals[a]
            c["mapped"] += 1
            c["activity"] += bool(int(r["activities"]))
            c["located_hits"] += int(r["located"]) * ok
            c["identity"] += int(r["matched"])
            c["hits"] += int(r["matched"]) * ok
            c["eligible"] += int(r["same"])
            c["old_identity"] += int(r["matched"]) * int(r["old"])
            c["old_direct"] += int(r["same"]) * int(r["old"])
            c["alternative"] += bool(int(r["pick"]) and r["pick"] != r["selected"])
            if first(decisions[n, "prior", k]) == "missing_identity":
                c["recover"] += int(r["matched"]) * ok
                c["extra_miss"] += int(r["matched"]) * (1 - ok)
            elif decisions[n, "prior", k]["identity"] == "1":
                c["lost"] += (1 - int(r["matched"])) * ok
        assert all(c["mapped"] == 390 for c in totals.values())
        save(out / "identity.csv", [dict(arm=a, **c) for a, c in totals.items()])

        refs = {
            n: (g, reference(q))
            for n, q, _, g in labels(s / "beam-full-2026-12-17")
            if g
        }
        ranks = {(r["name"], r["side"]): r for r in csv_rows(out / "rank.csv")}
        values = defaultdict(dict)
        details = defaultdict(Counter)
        for n, _, ctx, _, bank in records(s, notes, prior.joinpath("prior", "prior")):
            if n not in refs:
                continue
            g, dates = refs[n]
            for i, k in enumerate("ab"):
                row = ranks[n, k]
                assert row["context"] == ctx
                for a in METHODS:
                    c = details[a]
                    uid = int(row[a])
                    w = bank.get(uid)
                    source = bool(w and w.turn in g[i])
                    right = source and compatible(
                        [w.src["year"], *divmod(w.src["day"], 100)], dates[i]
                    )
                    c["n"] += 1
                    c["sent"] += bool(uid)
                    c["source"] += source
                    c["day"] += int(right)
                    c["changed"] += row[a] != row["fields"]
                    values[a][n + k] = int(right)
                    if i == 1:
                        c["pairs"] += values[a][n + "a"] * int(right)
        assert all(c["n"] == 390 for c in details.values())
        save(out / "rank-scores.csv", [dict(arm=a, **c) for a, c in details.items()])
        save(
            out / "rank-paired.csv",
            [
                dict(arm=a, **interval(values["fields"], values[a]))
                for a in ("pooled", "attention")
            ],
        )


if __name__ == "__main__":
    s, notes, lab, base, cache = map(Path, sys.argv[1:])
    out = lab / "output"
    seal = out / "vector-seal.csv"
    assert sha(seal) == sha(notes / Evaluation.study / "results/vector-seal.csv")
    for r in csv_rows(seal):
        assert (
            sha((cache if r["file"] == "vectors.csv" else out) / r["file"])
            == r["sha256"]
        )
    score(s, notes, lab, base.joinpath(*(["prior"] * 4)), experiment=Evaluation())
