"""Spend a fixed reader allowance on whole statements or a focus plus short excerpts."""

import json
import math
from collections import Counter
from pathlib import Path

from measure import save, sha
from operation_router import fragment
from operation_router_dense import short
from reader import load
from role_match_inputs import bundles
from selective_open import lines, police, render
from span_read import LIMIT
from timeline_axes import keywords

MODES = ("whole", "mixed")
MORE = ("short", "value")


def offers(bank, keys, queries):
    target = set().union(*(keywords(q) for q in queries))
    terms = {
        (k, j): keywords(row[2]) & target for k in keys for j, row in enumerate(bank[k])
    }
    freq = Counter(
        w
        for k in keys
        for w in set().union(*(terms[k, j] for j in range(len(bank[k]))))
    )
    weights = {w: math.log((len(keys) + 1) / (n + 0.5)) for w, n in freq.items()}
    best = []
    rest = []
    for p, k in enumerate(keys):
        group = []
        for j, (_, _, raw, *_) in enumerate(bank[k]):
            score = sum(weights[w] for w in sorted(terms[k, j])) / math.sqrt(
                8 + len(keywords(raw))
            )
            group.append((-score, p, j, k, len(raw)))
        ordered = sorted(group)
        best.append(ordered[0])
        rest.extend(ordered[1:])
    return sorted(best), sorted(rest), target


def assemble(bank, first, rest, target, mode):
    mixed = mode != "whole"
    rows = []
    left = LIMIT
    if mixed:
        allowance = min(
            16 if mode in MORE else 32,
            LIMIT // max(1, len(first)) - len(short(len(first))) - 2,
        )
        assert allowance >= 1
        for _, _, j, k, n in first:
            a, b = fragment(bank[k][j][2], allowance, target)
            if a == b:
                a, b = 0, min(n, allowance)
            left -= b - a + len(short(len(rows))) + 2
            rows.append((k, j, a, b))
        assert left >= 0
        order = list(range(len(first)))
        if mode == "value":
            order.sort(
                key=lambda i: (
                    first[i][0]
                    / math.sqrt(max(1, first[i][4] - rows[i][3] + rows[i][2]))
                )
            )
        for i in order:
            _, _, j, k, n = first[i]
            cost = n - (rows[i][3] - rows[i][2])
            if cost <= left:
                rows[i] = (k, j, 0, n)
                left -= cost
    for _, _, j, k, n in rest if mixed else first + rest:
        cost = n + len(short(len(rows))) + 2
        if cost <= left:
            rows.append((k, j, 0, n))
            left -= cost
    cost, shown = render(bank, rows, set())
    assert cost == LIMIT - left and (not mixed or len(shown) == len(first))
    return rows, cost


def trial(bank, keys, queries, modes=MODES):
    first, rest, target = offers(bank, keys, queries)
    return {m: assemble(bank, first, rest, target, m) for m in modes}


def run(s, notes, base, axes, packets, out, modes=MODES):
    folder = out / "layouts"
    folder.mkdir()
    files = []
    stats = []
    for scope, views in bundles(s, notes, base, axes, packets):
        bank = {
            "u" + k: v for k, v in load(base / "graph" / (scope + ".json"))[1].items()
        }
        layouts = {}
        for key, (q, draft, mat) in views.items():
            layouts[key] = {}
            for m, (rows, cost) in trial(bank, list(mat), [q, *draft], modes).items():
                layouts[key][m] = rows
                stats.append(
                    {
                        "key": key,
                        "method": m,
                        "chars": cost,
                        "turns": len({r[0] for r in rows}),
                        "rows": len(rows),
                    }
                )
        path = folder / (scope + ".json")
        path.write_text(json.dumps(layouts, separators=(",", ":")))
        files.append(str(path.relative_to(out)))
        print(scope, flush=True)
    fiction = []
    bank, expected, _ = police(notes)
    for key, packet in expected.items():
        _, original = render(bank, lines(packet["ptr"]), set())
        for m, (rows, cost) in trial(
            bank, list(original), ["Which observation happened first?"], modes
        ).items():
            _, shown = render(bank, rows, set())
            assert shown == original
            fiction.append(
                {"key": key, "method": m, "intact": len(shown), "chars": cost}
            )
    assert len(files) == 100 and len(stats) == 8000 and len(fiction) == 80
    save(out / "layouts.csv", stats)
    save(out / "fiction.csv", fiction)
    save(
        out / "packet-seal.csv",
        [
            {"file": k, "sha256": sha(out / k)}
            for k in [*files, "layouts.csv", "fiction.csv"]
        ],
    )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--alternative", action="store_true")
    parser.add_argument("paths", nargs=6, type=Path)
    args = parser.parse_args()
    run(*args.paths, modes=MORE if args.alternative else MODES)
