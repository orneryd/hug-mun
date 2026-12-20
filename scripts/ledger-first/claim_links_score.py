"""Score fixed choices and audit first unmet conditions after both seals."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from attach_score import compatible, reference
from claim_links_trial import ARMS
from clauses import csv_rows
from comparable_score import police
from competing_audit import interval
from contradiction_score import calendar
from contradiction_trial import records
from measure import save, sha
from resolve_audit import labels


def first(r):
    if int(r["prior"]):
        return "already_verified"
    if int(r["added"]):
        return "newly_verified"
    for field in ("uid", "safe", "identity", "unique", "full", "wanted"):
        if not int(r[field]):
            return "missing_" + field
    if int(r["oldRole"]) and r["oldRole"] != r["wanted"]:
        return "other_known_role"
    if r["wanted"] not in r["claims"].split():
        return "no_matching_claim"
    if r["eligible"].split().count(r["wanted"]) != 1:
        return "unconfirmed_or_multiple"
    return "pass_disabled"


def score(s, notes, lab, prior, *, experiment=None):
    study = notes / (experiment.study if experiment else "temporal-claim-links")
    arms = experiment.arms if experiment else ARMS
    out = lab / "output"
    folders = [(out, "results")]
    if not experiment:
        folders.append((lab / "fragment", "fragment"))
    for folder, ref in folders:
        assert sha(folder / "frozen.csv") == sha(study / ref / "frozen.csv")
        for r in csv_rows(folder / "frozen.csv"):
            assert sha(folder / r["file"]) == r["sha256"]
    for folder, _ in folders:
        police(notes, folder)
    b = s / "beam-full-2026-12-17"
    labels_by_name = {n: (g, reference(q)) for n, q, _, g in labels(b) if g}
    before = {
        (r["name"], r["side"]): r
        for r in csv_rows(prior / "output/selections.csv")
        if r["arm"] == "both"
    }
    fills = {
        (r["name"], r["side"])
        for r in csv_rows(prior / "output/changes.csv")
        if r["arm"] == "both"
    }
    assert len(labels_by_name) == 195 and len(fills) == 8
    decisions = {
        (r["name"], r["arm"], r["side"]): r for r in csv_rows(out / "decisions.csv")
    }
    counts = defaultdict(Counter)
    metrics = defaultdict(dict)
    reasons = defaultdict(Counter)
    contexts = {}
    for n, _, context, _, bank in records(s, notes, prior / "prior/prior"):
        contexts[n] = context
        for a in arms:
            for i, k in enumerate("ab"):
                r = decisions[n, a, k]
                old = before[n, k]
                assert r["uid"] == old["uid"] and r["prior"] == old["verified"]
                uid = int(r["uid"])
                w = bank.get(uid // 2)
                checked = int(r["verified"])
                c = counts[a, "panel"]
                c["n"] += 1
                c["selected"] += bool(uid)
                c["verified"] += checked
                c["new"] += int(r["added"])
                if n not in labels_by_name:
                    continue
                groups = ["mapped"]
                if (n, k) in fills:
                    groups.append("recent_fills")
                g, pts = labels_by_name[n]
                day = int(
                    bool(
                        w
                        and w.turn in g[i]
                        and compatible(
                            [w.src["year"], *divmod(w.src["day"], 100)], pts[i]
                        )
                    )
                )
                metrics[a, "day"][n + k] = day
                metrics[a, "checked_day"][n + k] = day * checked
                if i:
                    for key in ("day", "checked_day"):
                        metrics[a, key + "_pair"][n] = (
                            metrics[a, key][n + "a"] * metrics[a, key][n + "b"]
                        )
                for group in groups:
                    c = counts[a, group]
                    c["n"] += 1
                    c["selected"] += bool(uid)
                    c["verified"] += checked
                    c["new"] += int(r["added"])
                    c["matches"] += day
                    c["checked_matches"] += day * checked
                    c["checked_misses"] += checked * (1 - day)
                    c["role_proposed"] += bool(uid and r["claims"])
                    c["role_grounded"] += bool(uid and r["eligible"])
                    c["requested_grounded"] += bool(
                        uid and r["wanted"] in r["eligible"].split()
                    )
                    c["query_added"] += bool(
                        uid and r["asked"] == "0" and int(r["wanted"])
                    )
                    if i and group == "mapped":
                        c["pairs"] += metrics[a, "day_pair"][n]
                        c["checked_pairs"] += metrics[a, "checked_day_pair"][n]
                    if a == "both":
                        t = reasons[group, first(r)]
                        t["n"] += 1
                        t["matches"] += day
    if experiment:
        experiment.diagnostics(s, notes, lab, prior, decisions, metrics)
    cols = [
        "n",
        "selected",
        "verified",
        "new",
        "matches",
        "checked_matches",
        "checked_misses",
        "role_proposed",
        "role_grounded",
        "requested_grounded",
        "query_added",
        "pairs",
        "checked_pairs",
    ]
    assert all(
        counts[a, "mapped"]["n"] == 390
        and counts[a, "panel"]["n"] == 400
        and counts[a, "recent_fills"]["n"] == 8
        for a in arms
    )
    assert [counts["prior", "mapped"][k] for k in ("matches", "pairs", "verified")] == [
        121,
        36,
        9,
    ]
    save(
        out / "summary.csv",
        [
            {
                "arm": a,
                "split": group,
                **{
                    k: ""
                    if (group == "panel" and k not in cols[:4])
                    or (group == "recent_fills" and k in cols[-2:])
                    else c[k]
                    for k in cols
                },
            }
            for (a, group), c in counts.items()
        ],
    )
    save(
        out / "reasons.csv",
        [{"split": group, "first": key, **c} for (group, key), c in reasons.items()],
    )
    save(
        out / "paired.csv",
        [
            {"arm": a, "measure": k, **interval(metrics["prior", k], metrics[a, k])}
            for a in arms[1:]
            for k in ("checked_day", "checked_day_pair")
        ],
    )
    calendar(
        out,
        {
            "original": b / "data",
            "corrected-v1": prior
            / "prior/prior/prior/prior/prior/prior/prior/prior/corrected",
        },
        metrics,
        contexts,
    )


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
