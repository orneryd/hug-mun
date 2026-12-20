"""Filter and order pairs without labels. Score only after sealing ordered options."""

import sys
from itertools import product
from pathlib import Path

from event_year import alternatives, consensus, inspect
from event_year_trial import walk
from measure import save, sha
from recursive_reports import READERS, STUDY
from report_answers import prepare


def candidates(bank, targets, lists):
    left, right = [
        [(i, inspect(bank, i, target)[1]) for i in ids]
        for ids, target in zip(lists, targets, strict=True)
    ]
    pairs = []
    for (a, (i, x)), (b, (j, y)) in product(enumerate(left), enumerate(right)):
        if i == j or not x or not y:
            continue
        variants = alternatives(x, y)
        if variants:
            pairs.append(
                ((a + b, max(a, b), a, b), i, j, not x[0] or not y[0], variants)
            )
    return sorted(pairs)


def predict(s, notes, prior, lab):
    lab.mkdir()
    paths = {}
    cases = {}
    for n, arm, bank, targets, lists, _ in prepare(s, notes, prior, STUDY, READERS):
        options = []
        for (_, _, a, b), i, j, partial, variants in candidates(bank, targets, lists):
            k = len(paths)
            paths[k] = variants
            options.append(
                (
                    k,
                    {
                        "name": n,
                        "arm": arm,
                        "left": a + 1,
                        "right": b + 1,
                        "a": i + 1,
                        "b": j + 1,
                        "partial": int(partial),
                    },
                )
            )
        cases[n, arm] = options
    assert len(cases) == 400
    distances = walk(prior, lab, paths)
    pairs = []
    decisions = []
    for (n, arm), options in cases.items():
        valid = []
        for k, row in options:
            d = consensus(distances[k])
            pairs.append({**row, "days": d if d is not None else "U"})
            if d is not None:
                valid.append((row, d))
        for policy in ("anchored", "same_year"):
            eligible = [
                (r, v) for r, v in valid if policy == "same_year" or not r["partial"]
            ]
            vals = [v for _, v in eligible]
            value = consensus(vals)
            decisions.append(
                {
                    "name": n,
                    "arm": arm,
                    "policy": policy,
                    "n": len(vals),
                    "unique": len(set(vals)),
                    "first": vals[0] if vals else "U",
                    "unanimous": value if value is not None else "U",
                }
            )
    save(lab / "options.csv", pairs)
    save(lab / "selection.csv", decisions)
    save(
        lab / "pair-seal.csv",
        [
            {"file": f, "sha256": sha(lab / f)}
            for f in (
                "options.csv",
                "selection.csv",
                "chain.csv",
                "dated.csv",
                "arcs.csv",
            )
        ],
    )


if __name__ == "__main__":
    predict(*map(Path, sys.argv[1:]))
