"""Disentangle pool and term-frequency effects. Couple endpoints only on collision."""

import sys
from pathlib import Path

from clauses import csv_rows
from endpoint_refs import fragments
from independent_search import terms
from measure import save, sha
from parallel_search import structured
from window_pack import questions
from window_select import score, strength
from window_trial import records


def assign(left, right, joint):
    # The global optimum uses the best or second-best positive option per side.
    def best(x):
        return sorted((j for j in x if x[j] > 0), key=lambda j: -x[j])[:2] + [0]

    a, b = best(left), best(right)
    if not joint or a[0] != b[0] or not a[0]:
        return a[0], b[0]
    keep_a = left[a[0]] + right.get(b[1], 0)
    keep_b = right[b[0]] + left.get(a[1], 0)
    return (a[0], b[1]) if keep_a >= keep_b else (a[1], b[0])


def choose(asks, extra, fields, weights, union, joint):
    a, b = [x | y if union else x for x, y in zip(asks, extra, strict=True)]
    values = []
    for old, q in zip(asks, [a, b], strict=True):
        values.append(
            {
                j: score(old, a & b, v, weights, True)
                + 0.5 * score(q - old, a & b, v, weights, True)
                for j, v in fields.items()
            }
        )
    return assign(*values, joint)


def select(s, notes, lab):
    for row in csv_rows(notes / "temporal-attention-window/results/seal.csv"):
        assert sha(lab / row["file"]) == row["sha256"]
    previous = {
        (r["name"], r["arm"], r["side"]): int(r["local"])
        for r in csv_rows(lab / "picks.csv")
    }
    qs = questions(s, notes)
    results = []
    patches = {}
    for n, arm, bank, idf, _ in records(s, notes, lab):
        q, words, x = qs[n]
        asks = [set(terms(structured(words, x, k, True))) for k in "ab"]
        extra = [set(terms(t)) for t in (fragments(q) or ("", ""))]
        fields = {j: strength(w.words) for j, w in bank.items()}
        options = {}
        for key, union, joint in [
            ("local", False, False),
            ("distinct", False, True),
            ("union", True, False),
            ("joint", True, True),
        ]:
            options[key] = choose(asks, extra, fields, idf, union, joint)
        assert options["local"] == tuple(previous[n, arm, k] for k in "ab")
        if arm.startswith("deep"):
            patches[n, arm] = fields, idf, asks, extra, options
        else:
            options["cross"] = options["local"]
        results.append((n, arm, options))
    for (n, arm), (fields, _, asks, extra, options) in patches.items():
        other = "deep16" if arm == "deep32" else "deep32"
        options["cross"] = choose(
            asks, extra, fields, patches[n, other][1], False, False
        )
    save(
        lab / "joint.csv",
        [
            dict(name=n, arm=arm, side=k, **{a: pair[i] for a, pair in options.items()})
            for n, arm, options in results
            for i, k in enumerate("ab")
        ],
    )
    save(
        lab / "joint-seal.csv",
        [{"file": "joint.csv", "sha256": sha(lab / "joint.csv")}],
    )


if __name__ == "__main__":
    select(*map(Path, sys.argv[1:]))
