"""Scoring-only counterfactuals. This module never proposes evidence."""

import json
import shutil
import sys
from pathlib import Path
from statistics import mean

from clauses import csv_rows
from competing_audit import interval
from joint_assignment import certificate, forced, greedy, solve
from joint_assignment_pairs import STUDY, matrix
from line_evidence_score import historic
from measure import save
from pair_alignment import data, examples
from pair_alignment_score import decode, replay
from reader import digest
from timeline_axes import keywords
from timeline_axes_score import fixed

METHODS = ("greedy", "reverse", "joint", "necessary")


def align(lines, ref, bits, checks):
    n, m = len(lines), len(ref)
    assert len(bits) == n * m and set(bits) <= set("01")
    options = [[j for j in range(m) if bits[i * m + j] == "1"] for i in range(n)]
    a, b = ([keywords(t) for t in ts] for ts in (lines, ref))
    weights = {
        (i, j): len(a[i] & b[j]) / max(1, len(a[i] | b[j]))
        for i, x in enumerate(options)
        for j in x
    }
    left = sorted(range(n), key=lambda i: digest(lines[i]))
    right = sorted(range(m), key=lambda j: digest(ref[j]))
    joint = solve(weights, left, right)
    checks.append(certificate(weights, joint))
    return {
        "greedy": greedy(options),
        "reverse": greedy([list(reversed(x)) for x in options]),
        "joint": joint,
        "necessary": forced(weights, left, right, joint, checks),
    }


def restore(env, group, lines, r, seen):
    bits = iter(r["bits"][1:])

    def choose(p, key):
        bit = next(bits)
        assert bit in ("0", "1") and seen.setdefault(key, bit) == bit
        return "YES" if bit == "1" else "NO"

    recorded = matrix(env, group, lines, r["mode"], choose)
    assert {k: str(v) for k, v in recorded.items()} == r


def tables(rows, out):
    aggregate = []
    paired = []
    changes = {}
    for arm in ("raw", "other"):
        for method in METHODS:
            sample = [r for r in rows if r["arm"] == arm and r["method"] == method]
            assert len(sample) == 200
            aggregate.append(
                {
                    "arm": arm,
                    "method": method,
                    "n": len(sample),
                    **{
                        k: sum(x[k] for x in sample)
                        for k in (
                            "expected",
                            "hits",
                            "extra",
                            "complete",
                            "perfect",
                            "retained",
                            "added",
                            "lost",
                            "zero",
                        )
                    },
                    **{
                        k: round(100 * mean(x[k] for x in sample), 4)
                        for k in ("recall", "precision", "tau")
                    },
                }
            )
            for metric in ("recall", "precision", "tau"):
                values = {r["name"]: r[metric] for r in sample}
                if method == "greedy":
                    changes[arm, metric] = values
                    continue
                base = changes[arm, metric]
                paired.append(
                    {
                        "arm": arm,
                        "method": method,
                        "metric": metric,
                        "delta_pp": round(
                            100 * (mean(values.values()) - mean(base.values())), 4
                        ),
                        **interval(base, values),
                    }
                )
                if method == "joint":
                    changes[arm, metric, "diff"] = {
                        k: v - base[k] for k, v in values.items()
                    }
    for metric in ("recall", "precision", "tau"):
        a, b = (changes[arm, metric, "diff"] for arm in ("other", "raw"))
        paired.append(
            {
                "arm": "raw_minus_other",
                "method": "joint",
                "metric": metric,
                "delta_pp": round(100 * (mean(b.values()) - mean(a.values())), 4),
                **interval(a, b),
            }
        )
    save(out / "summary.csv", aggregate)
    save(out / "paired.csv", paired)


def score(s, notes, pairs, out):
    env, groups = data(s)
    old = dict(historic(s, env, {name: q for name, q, _ in groups}))
    path = out / "matrices.csv"
    if not path.exists():
        shutil.copyfile(notes / STUDY / path.name, path)
    results = []
    checks = []
    seen = {}
    for arm in ("raw", "other"):
        rows = [r for r in csv_rows(path) if r["mode"] == arm]
        for (group, lines), r, prior in zip(
            examples(groups, {}, arm),
            rows,
            csv_rows(pairs / (arm + ".csv")),
            strict=True,
        ):
            name, q, _ = group
            ref = q["rubric"]
            n, m = len(lines), len(ref)
            assert prior["name"] == name and prior["mode"] == arm
            restore(env, group, lines, r, seen)
            before = len(seen)
            raw = replay(env, group, lines, prior, seen)
            assert len(seen) == before
            choices = align(lines, ref, r["bits"][1:], checks)
            first = set(choices["greedy"].items())
            if arm == "raw":
                assert {
                    i: k - 1 for i, k in enumerate(decode(m, n, prior["bits"])) if k
                } == choices["greedy"]
            else:
                assert raw == [
                    next(
                        (i + 1 for i in range(n) if r["bits"][i * m + j + 1] == "1"), 0
                    )
                    for j in range(m)
                ]
            for method, picks in choices.items():
                selected = set(picks.items())
                canon = [
                    ref[picks[i]] if i in picks else x for i, x in enumerate(lines)
                ]
                tau = fixed(env, ref, canon, list(range(n)))
                if arm == "raw" and method == "greedy":
                    assert tau == raw["tau_norm"] and len(picks) / m == raw["recall"]
                results.append(
                    {
                        "name": name,
                        "arm": arm,
                        "method": method,
                        "expected": m,
                        "lines": n,
                        "yes": r["bits"].count("1"),
                        "hits": len(picks),
                        "extra": n - len(picks),
                        "complete": int(len(picks) == m),
                        "perfect": int(canon == ref),
                        "zero": int(not picks),
                        "retained": len(set(old[name].items()) & selected)
                        if arm == "raw"
                        else 0,
                        "added": len(selected - first),
                        "lost": len(first - selected),
                        "recall": len(picks) / m,
                        "precision": len(picks) / n,
                        "tau": tau,
                    }
                )
    assert (
        len(checks) == 400 + sum(r["hits"] for r in results if r["method"] == "joint")
        and len(results) == 1600
    )
    print(len(seen), "distinct prompts")
    (out / "matching.jsonl").write_text("".join(json.dumps(x) + "\n" for x in checks))
    save(out / "assignments.csv", results)
    tables(results, out)


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
