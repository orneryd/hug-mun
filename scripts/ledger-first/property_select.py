"""Select literal-bearing observations without access to scoring metadata."""

import re
from collections import Counter

from chain_read import render
from clauses import tokens
from event_frames import METRIC
from property_ingest import DATE, UPDATE


def ranker(question, paths, records):
    words = tokens(question)
    units = set(re.findall(r"[%$€£]|\w+", question.casefold()))
    metrics = {m[0].casefold() for m in METRIC.finditer(question)}
    dates = set(DATE.findall(question))

    def rank(k, arm):
        p = paths[k]
        row = records[k]
        lexical = len(tokens(p["Quote"]) & words)
        base = (-lexical, p["Turn"], p["Offset"])
        if arm == "D":
            return base
        score = 3 * len(metrics.intersection(row["metrics"])) + 2 * int(
            bool(units.intersection(row["units"]))
        )
        score += 2 * int(bool(dates.intersection(row["dates"])))
        score += int(bool(row["update"] and UPDATE.search(question)))
        score += int(bool(row["metrics"] or row["units"])) + int(row["reported"])
        if arm == "R":
            explicit = (
                bool(row["participant"]) and set(row["participant"].split()) <= units
            )
            score += (
                4 * int(explicit)
                + 2 * int(row["part"] in units)
                + int(bool(units.intersection(row["hints"])))
            )
            score += int(explicit and any(v[3] for v in row["values"]))
        return (-score - lexical, *base)

    return rank


def select(
    paths,
    index,
    records,
    original,
    question,
    cap,
    arm,
    exchange=True,
    *,
    priority=None,
    extra=(),
):
    def turn(k):
        return paths[k]["Turn"]

    chosen = set(original)
    counts = Counter(map(turn, original))
    pool = [
        k
        for t in counts
        for k in index[t]
        if k not in chosen and records.get(k, {}).get("values")
    ]
    if extra:
        assert all(k not in chosen and records[k]["values"] for k in extra)
        pool.extend(sorted(set(extra) - set(pool)))
    words = tokens(question)
    overlap = {k: len(words & tokens(paths[k]["Quote"])) for k in [*original, *pool]}
    donors = {k for k in original if not re.search(r"\d", paths[k]["Quote"])}
    rank = priority if priority is not None else ranker(question, paths, records)
    additions = []
    removed = []
    size = len(render(paths, original))
    assert size <= cap and len(chosen) == len(original)
    for k in sorted(pool, key=lambda x: rank(x, arm)):
        # At most two gap markers shrink when inserting a clause.
        need = size + len(paths[k]["Quote"]) - 3 - cap
        if need <= 0:
            length = len(render(paths, [*chosen, k]))
        else:
            length = cap + 1
        if length > cap:
            if not exchange:
                continue
            candidates = [
                x
                for x in donors
                if (turn(x) == turn(k) or counts[turn(x)] > 1)
                and overlap[x] <= overlap[k]
                and len(paths[x]["Quote"]) + 6 >= need
            ]
            for x in sorted(
                candidates,
                key=lambda x: (
                    overlap[x],
                    turn(x) != turn(k),
                    -len(paths[x]["Quote"]),
                    turn(x),
                    paths[x]["Offset"],
                ),
            ):
                length = len(render(paths, [*(chosen - {x}), k]))
                if length <= cap:
                    donors.remove(x)
                    chosen.remove(x)
                    counts[turn(x)] -= 1
                    removed.append(x)
                    break
            else:
                continue
        chosen.add(k)
        additions.append(k)
        counts[turn(k)] += 1
        size = length
        if len(additions) == 24:
            break
    if extra:
        assert (
            set(map(turn, original))
            <= set(map(turn, chosen))
            <= set(map(turn, original)) | set(map(turn, extra))
        )
    else:
        assert set(map(turn, original)) == set(map(turn, chosen))
    assert all(k in chosen or not re.search(r"\d", paths[k]["Quote"]) for k in original)
    assert len(render(paths, chosen)) == size <= cap
    stats = {
        "added": len(additions),
        "removed": len(removed),
        "removed_chars": sum(len(paths[k]["Quote"]) for k in removed),
        "roles": sum(bool(records[k]["participant"]) for k in additions),
        "ambiguous": sum(records[k]["conflict"] for k in additions),
        "candidates": sum(any(v[3] for v in records[k]["values"]) for k in additions),
    }
    return sorted(chosen, key=lambda k: (turn(k), paths[k]["Offset"])), stats
