"""Count independent observations once. Never use the authored key to propose a follow-up."""

import sys
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import combinations
from pathlib import Path

from action_windows_tracks import compare, worlds
from clarifications import extract, statement
from clauses import csv_rows
from measure import save
from witness import conflicts, domains, inputs, mask


def origins(rows):
    seen = {}
    for source, i, value in rows:
        if source in seen and seen[source] != (i, value):
            raise ValueError("conflicting copies require review")
        seen[source] = (i, value)
    return tuple(sorted(seen.values()))


def trial(readings, outcomes, subjects, chars):
    size = len(subjects)
    possible = [sorted({v[i] for v in readings}) for i in range(size)]

    @lru_cache(maxsize=32000)
    def remaining(rows):
        return frozenset(
            outcomes[j]
            for j, v in enumerate(readings)
            if sum(v[i] != x for i, x in rows) <= 1
        )

    @lru_cache(maxsize=5000)
    def ask(rows):
        # At most three different sources per observation. A new opinion can
        # disagree even if all the old ones agreed. Minimize worst-case ambiguity.
        opts = []
        for i in range(size):
            n = sum(k == i for k, _ in rows)
            if n < 3:
                counts = [
                    len(remaining(tuple(sorted(rows + ((i, v),))))) for v in possible[i]
                ]
                opts.append((max(counts), sum(counts), n, i))
        return min(opts)[-1] if opts else None

    @lru_cache(maxsize=5000)
    def disputed(rows):
        viable = [v for v in readings if sum(v[i] != x for i, x in rows) <= 1]
        options = []
        for i in range(size):
            witnesses = [v for k, v in rows if i == k]
            if len(witnesses) < 3 and len({v[i] for v in viable}) > 1:
                options.append((-len(set(witnesses)), i))
        return min(options)[1] if options else None

    def cases(actual):
        yield "clean", actual, None
        for i, options in enumerate(possible):
            for value in options:
                if actual[i] != value:
                    replaced = actual[:i] + (value,) + actual[i + 1 :]
                    yield "one", replaced, i
                    yield "two_same", replaced, i

    result = defaultdict(Counter)
    maximum = Counter()
    for j, actual in enumerate(readings):
        for case, start, fault in cases(actual):
            for method in (
                "copies_vote",
                "distinct",
                "twice",
                "three",
                "adaptive",
                "disputed",
            ):
                rows = []

                def add(
                    i,
                    repeat,
                    start=start,
                    case=case,
                    fault=fault,
                    actual=actual,
                    rows=rows,
                ):
                    source = (i, repeat)
                    value = (
                        start[i]
                        if repeat == 0
                        or (case == "two_same" and repeat == 1 and i == fault)
                        else actual[i]
                    )
                    text = statement(subjects[i], value)
                    parsed = extract(subjects[i], text, "strict")
                    assert parsed == value
                    rows.append((source, i, parsed))

                for i in range(size):
                    add(i, 0)
                if method in ("copies_vote", "distinct"):
                    if case == "two_same":
                        continue
                    # Three displays of each original occupy 15 slots.
                    rows *= 3
                    if method == "copies_vote":
                        keep = remaining(tuple(sorted((i, v) for _, i, v in rows)))
                    else:
                        keep = remaining(origins(rows))
                elif method in ("twice", "three"):
                    for i in range(size):
                        add(i, 1)
                        if method == "three":
                            add(i, 2)
                    keep = remaining(origins(rows))
                else:
                    while True:
                        observed = origins(rows)
                        keep = remaining(observed)
                        if len(keep) <= 1:
                            break
                        nxt = (
                            disputed(observed)
                            if method == "disputed"
                            else ask(observed)
                        )
                        if nxt is None:
                            break
                        add(nxt, sum(k == nxt for k, v in observed))
                n = len(rows)
                assert n <= 3 * size
                bill = chars + sum(
                    24 + len(statement(subjects[i], v)) for _, i, v in rows
                )
                assert bill <= 16000
                key = case, method
                maximum[key] = max(maximum[key], n)
                result[key].update(
                    cases=1,
                    displays=n,
                    sources=len(origins(rows)),
                    right=int(keep == {outcomes[j]}),
                    wrong=int(len(keep) == 1 and outcomes[j] not in keep),
                    conflict=int(not keep),
                    open=int(len(keep) > 1),
                    excluded=int(bool(keep) and outcomes[j] not in keep),
                )
                if case in ("clean", "one") and method != "copies_vote":
                    assert outcomes[j] in keep
                    if method in ("three", "adaptive", "disputed"):
                        assert len(keep) == 1
    return [
        {"case": c, "method": m, "max_displays": maximum[c, m], **row}
        for (c, m), row in result.items()
    ]


def run(s, notes, prior, out):
    items, spec, roads, texts = inputs(notes, s / "repeated-events-v1/windows")
    for i, r in items.items():
        r["pattern"] = mask(r["pattern"], texts[i]["text"])
    folder = out / "confirm_all"
    folder.mkdir()
    bad = conflicts(items, roads, prior / "reports/vehiclesRun/vehicles/native", folder)
    cutoff = max(r["received"] for r in items.values())
    pool = domains(items, spec["anchors"], roads, cutoff)
    feasible = list(worlds(pool, bad, 0))
    mapping = {items[i]["id"]: i for i in pool}
    (plan,) = [
        p
        for p in csv_rows(notes / "dialogue-links/contacts.csv")
        if p["asked"] == "both"
        and int(p["cut"]) == cutoff
        and int(p["unresolved"]) == 0
    ]
    subjects = plan["example"].split()
    readings = [tuple(w[mapping[k]][:2] for k in subjects) for w in feasible]
    outcomes = [
        tuple(w[i][0] for i in pool)
        + tuple(compare(w[i][1], w[j][1]) for i, j in combinations(pool, 2))
        for w in feasible
    ]
    assert len(feasible) == 180 and len(subjects) == 5 and len(set(outcomes)) == 120
    assert all(
        len({o for v, o in zip(readings, outcomes, strict=True) if v == key}) == 1
        for key in set(readings)
    )
    save(
        out / "corroboration.csv",
        trial(readings, outcomes, subjects, sum(16 + len(r["text"]) for r in texts)),
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
