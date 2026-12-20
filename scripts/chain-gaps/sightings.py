"""Provisional agreement among accessible reports. No write to the identity ledger."""

import re
import sys
from collections import Counter
from pathlib import Path

from clauses import csv_rows
from identity_slots_dates import verify
from measure import save, sha
from reader import load

COLORS = re.compile(
    r"\b(black|white|grey|gray|red|green|blue|silver|brown|yellow|orange|purple|gold|pink|beige|teal|maroon)\b",
    re.IGNORECASE,
)


def color(text):
    terms = {w.lower().replace("grey", "gray") for w in COLORS.findall(text)}
    return next(iter(terms)) if len(terms) == 1 else ""


def leads(target, options, pool, order, paint):
    if (
        len(order) != len(set(order))
        or target in order
        or not set(order) <= pool.keys()
    ):
        raise ValueError("invalid visibility")
    supporters = [
        (k, pool[k][0])
        for k in order
        if len(pool[k]) == 1
        and pool[k][0] in options
        and paint[target]
        and paint[k] == paint[target]
    ]
    votes = Counter(v for _, v in supporters)
    if len(votes) != 1:
        return "", "", supporters
    best = next(iter(votes))
    stable = best if votes[best] >= 2 else ""
    return best, stable, supporters


def collect(prior, out):
    vehicle = prior / "vehiclesRun"
    d = load(vehicle / "revisions.json")
    paint = {k: color(t) for k, t in d["sources"].items()}
    receipt = {
        r["tick"]: {m["id"]: m["names"].split() for m in r["members"]}
        for r in d["revisions"]
        if r["change"] == "receipt"
    }
    ranking = {
        (r["stage"], r["method"], r["subject"]): r["raw"].split()
        for r in csv_rows(vehicle / "selection.csv")
    }
    identities = csv_rows(prior / "identities.csv")
    results = []
    for r in identities:
        stage = r["stage"]
        cut = int(r["cut"])
        k = r["subject"]
        pool = (
            receipt[cut]
            if stage == "arrival"
            else {
                s["subject"]: s["possible"].split()
                for s in identities
                if s["stage"] == stage
            }
        )
        assert pool[k] == r["possible"].split()
        assert sum(len(d["sources"][x]) + 16 for x in pool) <= 16000
        test = len(pool[k]) > 1
        options = (
            pool[k] if test else sorted({v[0] for v in pool.values() if len(v) == 1})
        )
        for method in ("Pair", "flat", "single"):
            order = ranking["arrival" if stage == "arrival" else "final", method, k]
            a, b, support = leads(k, options, pool, order, paint)
            results.append(
                {
                    "stage": stage,
                    "subject": k,
                    "method": method,
                    "test": "ambiguous" if test else "masked",
                    "one": a,
                    "stable": b,
                    "mixed": int(len({v for _, v in support}) > 1),
                    "evidence": " ".join(x for x, v in support),
                }
            )
    assert len(results) == 270
    save(out / "leads.csv", results)
    save(
        out / "lead-seal.csv", [{"file": "leads.csv", "sha256": sha(out / "leads.csv")}]
    )


def score(notes, out):
    verify(notes, out, "lead-seal.csv", "chain-gaps")
    expected = {
        r["id"]: r["entity"]
        for r in csv_rows(notes / "temporal-agreement/routes-key.csv")
        if r["origin"] == r["id"]
    }
    rows = csv_rows(out / "leads.csv")
    summary = []
    for stage in dict.fromkeys(r["stage"] for r in rows):
        for m in ("Pair", "flat", "single"):
            for test in ("ambiguous", "masked"):
                subset = [
                    r
                    for r in rows
                    if r["stage"] == stage and r["method"] == m and r["test"] == test
                ]
                for arm in ("one", "stable"):
                    correct = sum(r[arm] == expected[r["subject"]] for r in subset)
                    abstain = sum(not r[arm] for r in subset)
                    summary.append(
                        {
                            "stage": stage,
                            "method": m,
                            "test": test,
                            "rule": arm,
                            "n": len(subset),
                            "correct": correct,
                            "wrong": len(subset) - correct - abstain,
                            "withheld": abstain,
                            "mixed_support": sum(int(r["mixed"]) for r in subset),
                        }
                    )
    save(out / "lead-summary.csv", summary)


if __name__ == "__main__":
    mode, notes, prior, out = sys.argv[1], *map(Path, sys.argv[2:])
    if mode == "collect":
        verify(notes, prior, "identity-seal.csv", "clarify")
        for f in ("revision-seal.csv", "history-seal.csv"):
            verify(notes, prior / "vehiclesRun", f, "revision-groups")
        collect(prior, out)
    elif mode == "score":
        score(notes, out)
    else:
        raise ValueError(mode)
