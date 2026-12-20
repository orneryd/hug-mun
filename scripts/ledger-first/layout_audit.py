"""Offline paired measurements. Retrieve prior evidence and verify both rubric sets."""

import json
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean

import numpy as np

from clauses import csv_rows
from client import DB
from identity_slots_dates import verify
from layout_reader import ARMS, SEED, SPLITS, STUDY
from layout_select import accept
from measure import save, sha
from reader import load
from repeated_search import STUDY as PRIOR
from role_match_score import records, rotated_references
from selective_open_witness import controls, witnesses
from timeline_axes_graph import graph


def compare(pairs):
    groups = defaultdict(lambda: defaultdict(list))
    for name, (a, b) in sorted(pairs.items()):
        groups[name.split("-")[0]][name.rsplit("-", 1)[0]].append(b - a)
    rng = np.random.default_rng(SEED)
    samples = np.zeros(10000)
    for split in SPLITS:
        blocks = list(groups[split].values())
        assert len(blocks) > 0 and len({len(b) for b in blocks}) == 1
        x = np.array([mean(b) for b in blocks])
        samples += rng.choice(x, (10000, len(x))).sum(axis=1) * len(blocks[0])
    lo, hi = np.quantile(samples / len(pairs), [0.025, 0.975])
    a, b = zip(*pairs.values())
    return {
        "n": len(pairs),
        "before": mean(a),
        "after": mean(b),
        "delta": mean(b) - mean(a),
        "lower": lo,
        "upper": hi,
        "wins": sum(y > x for x, y in pairs.values()),
        "ties": sum(y == x for x, y in pairs.values()),
        "losses": sum(y < x for x, y in pairs.values()),
    }


def project(notes, base, layouts, out):
    assert sha(out / "selections.csv") == sha(notes / STUDY / "selections.csv")
    verify(notes, layouts, "seal.csv", PRIOR)
    choices = load(layouts / "choices.json")
    rows = csv_rows(out / "selections.csv")
    checks = []
    writes = []
    keys = {}
    grouped = {}
    graphs = {
        r["scope"]: r["sha"]
        for r in csv_rows(notes / "temporal-event-spans/graphs.csv")
    }
    for r in rows:
        name = r["name"]
        if name not in grouped:
            scope = name.rsplit("-", 1)[0]
            f = base / "graph" / (scope + ".json")
            assert sha(f) == graphs[scope]
            bank = load(f)[1]
            grouped[name] = []
        line = int(r["line"])
        opts = choices[name + "_384"]["all"][line]
        rank = int(r["rank"])
        assert int(r["n"]) == len(opts) and accept(rank, len(opts)) == rank
        checks.append([rank, len(opts), 1, rank])
        assert len(grouped[name]) + 1 == line
        grouped[name].append([])
        if rank:
            turn, j = opts[rank - 1]
            lo, hi, raw = bank[str(turn)][j][:3]
            assert hi - lo == len(raw)
            keys[name, line] = (turn, j)
            writes.append(
                {
                    "id": len(writes),
                    "series": name,
                    "idx": line,
                    "turn": turn,
                    "lo": lo,
                    "hi": hi,
                    "rank": turn,
                    "offset": lo,
                }
            )
    with DB(base / "probe", out / "suggestions.log") as db:
        projection = graph(db, writes)
    sequences = []
    for name, lines in grouped.items():
        order = projection.get(name, [])
        for line in order:
            t, j = keys.pop((name, line))
            lines[line - 1] = [[t, j]]
        sequences.append(
            {
                "name": name,
                "selected": len(order),
                "positions": " ".join(map(str, order)),
            }
        )
    assert not keys
    save(out / "discussion.csv", sequences)
    (out / "suggestions.json").write_text(json.dumps(grouped, sort_keys=True))
    (out / "rank.jsonl").write_text(json.dumps(checks) + "\n")
    print(len(rows), len(writes))


def audit(s, notes, base, packets, layouts, out):
    project(notes, base, layouts, out)
    grouped = load(out / "suggestions.json")
    _, bits = controls(notes, packets)
    rotated = rotated_references(s)
    choices = load(layouts / "choices.json")
    baseline = {
        (r["name"], int(r["limit"])): r
        for r in csv_rows(notes / PRIOR / "ordering.csv")
        if r["width"] == "384" and r["method"] == "all"
    }
    rows = []
    totals = []
    routed = []
    seen = 0
    for name, cat, n, _, _, bank, _, groups, ref in records(s, base, packets):
        if n != 384:
            continue
        seen += 1
        if name not in grouped:
            assert cat != "event_ordering"
            continue
        picks = grouped.pop(name)
        opts = choices[name + "_384"]["all"][1:]
        first = [a[:1] for a in opts]
        assert len(picks) == len(opts)
        routed.append(
            {
                "name": name,
                "category": cat,
                "lines": len(opts),
                "empty": sum(not a for a in opts),
                "abstain": sum(bool(a) and not p for a, p in zip(opts, picks)),
                "changed": sum(bool(p) and p != a[:1] for a, p in zip(opts, picks)),
            }
        )
        if cat != "event_ordering":
            continue
        methods = {
            "first": first,
            "three": opts,
            "qwen": picks,
            "retain": [p or a for p, a in zip(picks, first)],
        }
        for method, selected in methods.items():
            variants = list(
                witnesses(bank, selected, groups, ref, rotated[name], bits[name])
            )
            result = variants[int(method == "three")]
            if method in ("first", "three"):
                expected = baseline.pop((name, result["limit"]))
                assert all(int(expected[k]) == v for k, v in result.items())
            rows.append(dict(name=name, method=method, **result))
    assert not grouped and not baseline and seen == 2000 and len(rows) == 800
    for m in ("first", "qwen", "retain", "three"):
        subset = [r for r in rows if r["method"] == m]
        totals.append(
            dict(
                method=m,
                **{
                    k: sum(x[k] for x in subset)
                    for k in (
                        "lines",
                        "assigned",
                        "targets",
                        "paired",
                        "eligible",
                        "linked",
                        "best",
                        "rotated",
                        "other",
                    )
                },
            )
        )
    changes = []
    for metric in ("linked", "best"):

        def arm(m, key=metric):
            return {r["name"]: r[key] / r["targets"] for r in rows if r["method"] == m}

        old = arm("first")
        for m in ("qwen", "retain", "three"):
            changes.append(
                dict(
                    metric=metric,
                    method=m,
                    **compare({name: (old[name], v) for name, v in arm(m).items()}),
                )
            )
    save(out / "routed.csv", routed)
    save(out / "ordering.csv", rows)
    save(out / "ordering-total.csv", totals)
    save(out / "ordering-delta.csv", changes)


def summary(notes, out):
    rows = csv_rows(out / "grades.csv")
    evidence = {
        (r["name"], r["method"]): r
        for r in csv_rows(notes / PRIOR / "details.csv")
        if r["width"] == "384"
    }
    results = []
    comparisons = []
    for version in ("original", "corrected"):
        pairs = defaultdict(dict)
        for r in rows:
            if r["version"] == version:
                pairs[r["name"]][r["arm"]] = r
        primary = {}
        for name, arms in pairs.items():
            a, b = [arms[k] for k in ARMS]
            x, y = [evidence[name, k] for k in ARMS]
            den = int(x[version + "_available"])
            assert x[version + "_available"] == y[version + "_available"]
            assert a["category"] == b["category"] == x["category"]
            change = (int(y[version]) - int(x[version])) / den if den else ""
            scores = [
                float(z["score"]) if z["score"] != "undefined" else None for z in (a, b)
            ]
            if a["phase"] == "pilot" and None not in scores:
                primary[name] = tuple(scores)
            results.append(
                {
                    "name": name,
                    "phase": a["phase"],
                    "version": version,
                    "category": a["category"],
                    "uncertain": a["score"],
                    "value": b["score"],
                    "terms": den,
                    "term_change": change,
                }
            )
        if len(primary) == 40:
            comparisons.append(dict(version=version, **compare(primary)))
        else:
            print("Incomplete primary", version, len(primary))
    save(out / "answer-pairs.csv", results)
    if comparisons:
        save(out / "answer-summary.csv", comparisons)


def checks(out):
    with (out / "checks.jsonl").open("w") as f:
        for name, k in (("rank", 0), ("gates", 0), ("votes", 1)):
            print(json.dumps([[k, *r] for r in load(out / (name + ".jsonl"))]), file=f)


if __name__ == "__main__":
    {"audit": audit, "summary": summary, "checks": checks}[sys.argv[1]](
        *map(Path, sys.argv[2:])
    )
