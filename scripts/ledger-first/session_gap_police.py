"""Minimum extra observations over feasible histories, without the answer key."""

import sys
from itertools import combinations
from pathlib import Path

from action_windows_revision import mask
from action_windows_tracks import conflicts, domains, inputs, worlds
from measure import save


def distinguishes(outcomes, columns):
    seen = {}
    for identity, facts in outcomes:
        key = tuple(facts[j] for j in columns)
        if seen.setdefault(key, identity) != identity:
            return False
    return True


def minimum(outcomes, count):
    if not outcomes:
        raise ValueError("no feasible history")
    # Identical columns (up to symbol renaming) partition histories identically.
    unique = {}
    for j in range(count):
        codes = {}
        signature = tuple(codes.setdefault(f[j], len(codes)) for _, f in outcomes)
        if len(codes) > 1:
            unique.setdefault(signature, j)
    for size in range(len(unique) + 1):
        for subset in combinations(unique.values(), size):
            if distinguishes(outcomes, subset):
                return subset
    return None


def inspect(items, anchors, roads, bad, cut):
    tags = {}
    for v, tag, _, _, seen in anchors:
        if seen <= cut:
            assert tags.setdefault(v, tag) == tag
    pool = domains(items, anchors, roads, cut)
    order = sorted(pool)
    paths = list(worlds(pool, bad, 0))
    if not paths:
        raise ValueError("no feasible history")
    identities = [tuple(p[i][0] for i in order) for p in paths]
    times = [tuple(p[i][1] for i in order) for p in paths]
    ambiguous = [i for i in order if len({p[i][0] for p in paths}) > 1]
    width = len(next(iter(tags.values())))
    assert all(len(tag) == width for tag in tags.values())
    columns = [
        (i, j)
        for i in ambiguous
        for j in range(width)
        if all(tags[p[i][0]][j] not in ("", "?") for p in paths)
    ]
    outcomes = [
        (ids, tuple(tags[p[i][0]][j] for i, j in columns))
        for ids, p in zip(identities, paths, strict=True)
    ]
    best = minimum(outcomes, len(columns))
    single = []
    for i in ambiguous:
        others = [k for k in order if k != i]
        # Even if every other identity and every report minute were known.
        if not distinguishes(
            [
                (p[i][0], (tuple(p[k][0] for k in others), t))
                for p, t in zip(paths, times, strict=True)
            ],
            (0, 1),
        ):
            single.append(items[i]["id"])
    if best is not None:
        assert len(best) >= len(single)
    return {
        "cut": cut,
        "available": len(order),
        "worlds": len(paths),
        "identities": len(set(identities)),
        "ambiguous": len(ambiguous),
        "time_suffices": int(
            distinguishes(list(zip(identities, times, strict=True)), range(len(order)))
        ),
        "required_reports": " ".join(single),
        "minimum": len(best) if best is not None else "impossible",
        "fields": " ".join(
            f"{items[columns[k][0]]['id']}@{columns[k][1] + 1}" for k in best or ()
        ),
    }


def run(notes, windows, lab):
    items, spec, roads, texts = inputs(notes, windows)
    for i, r in items.items():
        r["pattern"] = mask(r["pattern"], texts[i]["text"])
    bad = conflicts(items, roads, lab / "native", lab / "police")
    first = min(r["received"] for r in items.values())
    cuts = sorted(
        {r["received"] for r in items.values()}
        | {a[-1] for a in spec["anchors"] if a[-1] >= first}
    )
    results = [inspect(items, spec["anchors"], roads, bad, cut) for cut in cuts]
    save(lab / "police" / "minimum.csv", results)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
