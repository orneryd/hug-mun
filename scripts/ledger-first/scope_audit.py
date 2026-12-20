"""Exploratory post-score audit. No changes to the frozen predictions."""

import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from attach_score import compatible, reference
from claim_links import clause_check, valid, within
from claim_links_luna import read
from claim_links_score import first
from clauses import csv_rows
from comparable import archive, signature
from contradiction_trial import records
from measure import save, sha
from qualifier_scope import admit, attach, projection
from reader import digest
from resolve_audit import labels
from scope_luna import data, readings


def diagnose(words, claims, action, models):
    stages = [
        "still_blocked",
        "action_mismatch",
        "connector_or_role",
        "rule_scope",
        "model_scope",
        "accepted",
    ]
    paths = []
    t = words.index("TARGET") + 1
    for c in claims.values():
        if c["state"] != "stated" or not (
            1 <= c["lo"] <= t <= c["hi"]
            and within(c)
            and c["action"] < t
            and c["predicate"] < t
        ):
            continue
        model = models["source", digest(data(words, c))]
        ch, (r, m), (lo, hi) = attach(words, c, action, model)
        if not 1 <= ch["prior"]["claim"] <= 5:
            continue
        reason = clause_check(words, c, t)[0]
        assert reason
        scoped = projection(words, c, action, lo - 1, hi)
        checks = [
            scoped["anchored"],
            scoped["aligned"],
            scoped["cue"],
            admit(r),
            admit(m),
        ]
        i = next((j for j, x in enumerate(checks) if not x), 5)
        assert valid(ch["both"]) == (i == 5)
        paths.append((i, reason))
    return stages[max(paths)[0]], " ".join(sorted({p[1] for p in paths}))


def audit(s, notes, lab, prior):
    out = lab / "output"
    assert sha(out / "frozen.csv") == sha(
        notes / "temporal-qualifier-scope/results/frozen.csv"
    )
    raw = read(s, notes)
    old = archive(s, notes, notes / "temporal-comparable/proposals.csv")
    models = readings(s, notes)
    rows = {
        (r["name"], r["side"]): r
        for r in csv_rows(out / "decisions.csv")
        if r["arm"] == "both"
    }
    blocked = {
        (r["name"], r["side"])
        for r in csv_rows(out / "cohort.csv")
        if int(r["blocked"])
    }
    refs = {
        n: (g, reference(q)) for n, q, _, g in labels(s / "beam-full-2026-12-17") if g
    }
    groups = defaultdict(Counter)
    years = []
    for n, _, _, _, bank in records(s, notes, prior / "prior/prior/prior"):
        if n not in refs:
            continue
        turns, points = refs[n]
        for i, k in enumerate("ab"):
            row = rows[n, k]
            if not int(row["uid"]):
                continue
            w = bank[int(row["uid"]) // 2]
            src = w.src
            match = int(
                w.turn in turns[i]
                and compatible([src["year"], *divmod(src["day"], 100)], points[i])
            )
            if first(row) == "missing_full":
                j = w.words.index("TARGET")
                local = w.words[max(0, j - 12) : j + 13]
                years.append(
                    {
                        "name": n,
                        "side": k,
                        "match": match,
                        "missing_year": int(not src["year"]),
                        "missing_day": int(not src["day"]),
                        "near_year_token": int(
                            any(re.fullmatch(r"(?:19|20)\d\d", x) for x in local)
                        ),
                        "other_turn_full_same_day": int(
                            any(
                                x.turn != w.turn
                                and src["day"]
                                and x.src["day"] == src["day"]
                                and x.src["year"]
                                for x in bank.values()
                            )
                        ),
                        "requested": int(row["wanted"] in row["eligible"].split()),
                    }
                )
            if (n, k) not in blocked:
                continue
            key = ("source", digest(w.words))
            act = signature(w.words, old[key].get("a", {}))["action"]
            why, original = diagnose(w.words, raw[key], act, models)
            assert (why == "accepted") == bool(row["eligible"])
            groups[original, why]["positions"] += 1
            groups[original, why]["matches"] += match
    assert sum(c["positions"] for c in groups.values()) == 102
    save(
        out / "stages.csv",
        [
            {"original": orig, "next": stage, **counts}
            for (orig, stage), counts in groups.items()
        ],
    )
    save(out / "year-leads.csv", years)


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
