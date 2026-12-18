"""Read reference material only after freezing all selection and evidence."""

import sys
from collections import Counter
from itertools import product
from pathlib import Path

import numpy as np

from clauses import csv_rows
from clock_dates import dates
from joint_panel import MAIN
from joint_refs import pairs, strong
from joint_trial import ARMS
from measure import save, sha
from observation_audit import verify_scores
from reader import digest, load
from resolve_audit import labels
from temporal_evaluate import compare


def resample(out, notes):
    scopes = sorted({r["name"].rsplit("-", 1)[0] for r in out})
    draw = np.random.default_rng(20261217).integers(
        len(scopes), size=(10000, len(scopes))
    )

    def totals(key):
        g = Counter()
        for r in out:
            g[r["name"].rsplit("-", 1)[0]] += r[key] if key else 1
        return np.array([g[k] for k in scopes])[draw].sum(axis=1)

    results = []
    for a, b in [
        ("assisted", "fallback"),
        ("assisted", "rank1"),
        ("assisted", "joint"),
        ("joint", "independent"),
        ("joint", "apart"),
        ("joint", "fallback"),
    ]:
        for field in ["all", "attempts"]:
            x, y = (
                totals(arm + "_ordered")
                / totals(arm + "_pair" if field == "attempts" else "")
                for arm in [a, b]
            )
            lo, hi = np.quantile(x - y, [0.025, 0.975]) * 100
            delta = [r[a + "_ordered"] - r[b + "_ordered"] for r in out]
            results.append(
                {
                    "arm": a,
                    "baseline": b,
                    "denominator": field,
                    "gains": delta.count(1),
                    "losses": delta.count(-1),
                    "low_pp": round(lo, 2),
                    "high_pp": round(hi, 2),
                }
            )
    save(notes / "paired.csv", results)


def audit(lab, base, prior_notes, notes):
    index = load(lab / "index.json")
    choices = load(lab / "selected.json")
    trace = {(r["name"], r["arm"]): r for r in csv_rows(lab / "decisions.csv")}
    previous = {r["name"]: r for r in csv_rows(prior_notes / "matches.csv")}
    raw = load(lab / "typed.json")
    answers = load(lab / "cypher.json")
    assert answers == load(lab / "lean.json") and len(answers) == 944
    typed = dict(zip(product(choices, ARMS), raw[:800], strict=True))
    logs = set()
    for name, c in choices.items():
        assert index[name] == {k: c[k] for k in index[name]}
        assert bool(c["key"]) == (bool(c["options"]) and not strong(c["options"]))
        if c["key"]:
            logs.add(c["key"])
            assert load(lab / "votes" / (c["key"] + ".json")) == {
                "key": c["key"],
                "role": "UABC"[c["vote"]],
            }
    assert logs == {p.stem for p in (lab / "votes").glob("*.json")}
    out = []
    for name, q, _, groups in labels(base):
        if not groups:
            assert name not in previous
            continue
        x, y = groups
        c = choices[name]
        item = {
            "name": name,
            "within_required": int(not any(a != b for a, b in product(x, y))),
            "parsed": int(bool(c["refs"])),
            "asked": int(bool(c["key"])),
        }

        def supported(p, x=x, y=y):
            return p["a"]["turn"] in x and p["b"]["turn"] in y

        item["shortlist"] = int(any(map(supported, c["options"])))
        item["pool"] = int(
            any(
                map(
                    supported,
                    [
                        p
                        for a, b in product(c["left"], c["right"])
                        for p in pairs([a], [b])
                    ],
                )
            )
        )
        for a in ("fallback", "rank1"):
            for k in ("pair", "ordered"):
                item[a + "_" + k] = int(previous[name][a + "_" + k])
        for arm in ARMS:
            row = trace[name, arm]
            a, b = int(row["first"]), int(row["second"])
            item[arm + "_pair"] = int(row["pair"])
            item[arm + "_ordered"] = int(bool(int(row["pair"])) and a in x and b in y)
        r = typed[name, "assisted"]
        target = [[d for _, _, d in dates(v) if d] for v in q["time_points"]]
        item["ordered_full_dates"] = int([[r["dayA"]], [r["dayB"]]] == target)
        out.append(item)
    assert len(out) == 195 and sum(r["within_required"] for r in out) == 19
    for key in list(out[0])[1:]:
        print(
            key,
            sum(r[key] for r in out),
            sum(r[key] for r in out if r["within_required"]),
        )
    for arm in ARMS[:-1]:
        eligible = [r for r in out if r[arm + "_pair"]]
        assisted = [r for r in out if r["assisted_pair"]]
        size = min(len(eligible), len(assisted))
        for method, group in [(arm, eligible), ("assisted", assisted)]:
            order = sorted(
                group,
                key=lambda r, m=method: (
                    -int(trace[r["name"], m]["margin"]),
                    digest(r["name"]),
                ),
            )
            names = {r["name"] for r in order[:size]}
            for r in out:
                r[arm + "_equal_" + method] = int(r["name"] in names)
            print(arm, method, size, sum(r[method + "_ordered"] for r in order[:size]))
    save(notes / "matches.csv", out)
    resample(out, notes)


def grades(lab, prior, base, overlay, notes):
    verify_scores(lab, prior, base, overlay, "grades.csv", None, MAIN)
    compare(lab, MAIN, "fallback")
    frozen = {(r["name"], r["arm"]): r for r in csv_rows(prior / "grades.csv")}
    for row in csv_rows(lab / "grades.csv"):
        if row["arm"] in ("guarded", "epoch", "fallback"):
            assert frozen[row["name"], row["arm"]] == row
    for file in ["decisions.csv", "grades.csv", "comparisons.csv"]:
        (notes / file).write_bytes((lab / file).read_bytes())
    artifacts = [
        "index.json",
        "selected.json",
        "typed.json",
        "lean.json",
        "cypher.json",
        "coverage.csv",
        "decisions.csv",
        "grades.csv",
        "comparisons.csv",
        *(a + "/packets.json" for a in MAIN),
    ]
    save(notes / "hashes.csv", [{"file": f, "sha256": sha(lab / f)} for f in artifacts])


if __name__ == "__main__":
    {"audit": audit, "grades": grades}[sys.argv[1]](*map(Path, sys.argv[2:]))
