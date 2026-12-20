"""Evaluate sealed contrast choices, keeping the evidence path unchanged."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from attach_score import compatible, reference
from clauses import csv_rows
from competing_audit import interval
from contradiction_trial import records
from dial_score import movement_counts
from measure import save, sha
from resolve_audit import labels


def score(s, notes, lab):
    out = lab / "output"
    published = notes / "temporal-attention-contrasts/results"
    assert sha(out / "seal.csv") == sha(published / "seal.csv")
    for r in csv_rows(out / "seal.csv"):
        assert sha(out / r["file"]) == r["sha256"]
    data = csv_rows(out / "choices.csv")
    choices = {(r["name"], r["side"]): r for r in data}
    arms = list(data[0])[2:]
    assert len(choices) == len(data) == 440 and len(arms) == 6
    refs = {
        n: (g, reference(q)) for n, q, _, g in labels(s / "beam-full-2026-12-17") if g
    }
    results = defaultdict(dict)
    details = defaultdict(Counter)
    hits = []
    base = lab / "base"
    prior = {
        (r["name"], r["side"]): int(r["wanted"])
        for r in csv_rows(base / "output/decisions.csv")
        if r["arm"] == "prior"
    }
    native = {
        (r["name"], r["side"]): list(map(int, r["order"].split()))
        for r in csv_rows(notes / "temporal-attention-dials/results/native.csv")
    }
    support = Counter()
    for n, _, _, _, bank in records(s, notes, base.joinpath("base", *(["prior"] * 6))):
        if n not in refs:
            continue
        g, dates = refs[n]
        for i, k in enumerate("ab"):
            row = choices[n, k]
            wanted = prior[n, k]
            roles = {
                w.src["role"]
                for w in bank.values()
                if w.src["role"] and not w.src["condition"]
            }
            support["mapped"] += 1
            support["specified"] += bool(wanted)
            support["mixed_bank"] += bool(wanted and wanted in roles and len(roles) > 1)
            top = set(native[n, k])
            short = {
                bank[j].src["role"]
                for j in top
                if bank[j].src["role"] and not bank[j].src["condition"]
            }
            support["mixed_top"] += bool(wanted and wanted in short and len(short) > 1)
            # Label-only diagnostics. Never exported to the ranker.
            possible = {
                j
                for j, w in bank.items()
                if w.turn in g[i]
                and compatible([w.src["year"], *divmod(w.src["day"], 100)], dates[i])
            }
            hit = {
                "name": n,
                "side": k,
                "in_bank": int(bool(possible)),
                "in_top": int(bool(possible & top)),
            }
            for field in ("in_bank", "in_top"):
                support[field] += hit[field]
                support[field + "_pairs"] += int(
                    i == 1 and hit[field] and hits[-1][field]
                )

            for a in arms:
                uid = int(row[a])
                assert not uid or uid in top
                w = bank.get(uid)
                source = bool(w and w.turn in g[i])
                ok = source and compatible(
                    [w.src["year"], *divmod(w.src["day"], 100)], dates[i]
                )
                assert bool(ok) == (uid in possible)
                hit[a] = results[a][n + k] = int(ok)
                c = details[a]
                c["n"] += 1
                c["missing"] += not uid
                c["source"] += source
                c["day"] += int(ok)
                c["pairs"] += int(i == 1 and ok and results[a][n + "a"])
            hits.append(hit)
    assert (
        len(hits) == 390
        and details["original"]["day"] == 103
        and details["original_off"]["day"] == 118
    )
    save(out / "hits.csv", hits)
    save(out / "scores.csv", [dict(arm=a, **c) for a, c in details.items()])
    save(out / "roles.csv", [dict(support)])
    comparisons = []
    for a, b in [
        ("random", "near"),
        ("random_off", "near_off"),
        ("near_off", "near"),
        ("random_off", "random"),
        ("original", "near"),
        ("original_off", "near_off"),
    ]:
        changed = sum(
            choices[r["name"], r["side"]][a] != choices[r["name"], r["side"]][b]
            for r in hits
        )
        comparisons.append(
            dict(before=a, after=b, changed=changed, **interval(results[a], results[b]))
        )
    save(out / "paired.csv", comparisons)
    baseline = notes / "temporal-attention-dials/results"
    motion = csv_rows(baseline / "native-motion.csv")
    assert len(motion) == 40
    movements = []
    for r in motion:
        row = choices[r["report"], r["cut"]]
        assert row["original"] == r["stage2"]
        movements.append(dict(report=r["report"], cut=r["cut"], **row))
    counts = movement_counts(notes, movements, arms)
    assert len(counts) == len(arms) * 6
    save(out / "motion.csv", counts)
    for f in ("calendar.csv", "reports.csv"):
        assert sha(base / "output" / f) == sha(
            notes / "temporal-activity-action/results" / f
        )
    print("Scored movement choices. Calendar and vehicle outputs held fixed.")


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
