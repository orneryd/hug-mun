"""Distribute characters across all represented reports. No additional model calls."""

import json
import math
import sys
from collections import Counter
from pathlib import Path

from clauses import csv_rows
from identity_slots_dates import verify
from measure import save, sha
from operation_router import fragment
from operation_router_dense import label, restore_compact
from reader import load
from recursive_reports import READERS
from reopen_source import cost
from reopen_source_graph import STUDY
from span_read import LIMIT, bag

EXTRA = ("equal", "weighted", "neighbors")


def waterfill(maxima, weights, budget):
    """Largest common integer quota respecting individual saturation."""
    low, high = 0, budget + 1
    while low + 1 < high:
        middle = (low + high) // 2
        if sum(min(maxima[k], weights[k] * middle) for k in maxima) <= budget:
            low = middle
        else:
            high = middle
    return {k: min(maxima[k], low * weights[k]) for k in maxima}


def allocate(bank, keys, query, terms, scores, mode, *, priority=None):
    choices = {}
    represented = set(keys)
    for k in keys:
        near = set()
        if mode == "neighbors":
            for offset in (-2, -1, 1, 2):
                peer = "u" + str(int(k[1:]) + offset)
                if peer in represented:
                    near.update(terms[peer])

        def rank(i, near=near, k=k):
            words = bag(bank[k][i][2])
            return 3 * len(words & query) + len((words & near) - query)

        choices[k] = sorted(
            (i for i, x in enumerate(bank[k]) if any(c.isalnum() for c in x[2])),
            key=rank,
            reverse=True,
        )
    limit = (len(keys) + 3) // 4 if priority is None else priority
    mass = {k: 1 + int(mode != "equal" and j < limit) for j, k in enumerate(keys)}
    out = {k: [] for k in keys}
    remaining = LIMIT
    for depth in range(max(map(len, choices.values()))):
        current = {k: v[depth] for k, v in choices.items() if len(v) > depth}
        maxima = {
            k: cost(k, bank[k][i], (i, 0, len(bank[k][i][2])))
            for k, i in current.items()
        }
        caps = waterfill(maxima, mass, remaining)
        for k, i in current.items():
            span = bank[k][i]
            if caps[k] >= maxima[k]:
                a, b = 0, len(span[2])
            else:
                width = caps[k] - len(label(k, span[1], span[1])) - 1
                if width < 1:
                    continue
                a, b = fragment(span[2], width, query, scores)
                if not any(c.isalnum() for c in span[2][a:b]):
                    if depth:
                        continue
                    a = next(j for j, c in enumerate(span[2]) if c.isalnum())
                    b = min(len(span[2]), a + width)
            part = (i, a, b)
            used = cost(k, span, part)
            assert 0 < used <= caps[k]
            remaining -= used
            out[k].append(part)
        if remaining < 20:
            break
    assert all(out.values())
    ptr = {k: sorted(out[k]) for k in sorted(keys, key=lambda k: int(k[1:]))}
    assert restore_compact(bank, ptr)[0] == LIMIT - remaining
    return ptr, LIMIT - remaining


def run(s, notes, prior, lab):
    verify(notes, lab, "seal.csv", STUDY)
    before = load(lab / "packets.json")
    output = {}
    rows = []
    for r in csv_rows(prior / "views.csv"):
        scope = r["scope"]
        file = scope + ".json"
        assert sha(prior / "pool" / file) == r["pool"]
        pools = load(prior / "pool" / file)
        bank = {"u" + k: v for k, v in load(prior / "graph" / file)[1].items()}
        terms = {
            k: {w for x in xs for w in bag(x[2]) if len(w) > 2}
            for k, xs in bank.items()
        }
        freq = Counter(w for words in terms.values() for w in words)
        weights = {
            w: 1 + min(5, int(math.log((len(bank) + 1) / (v + 0.5))))
            for w, v in freq.items()
        }
        for i, q in enumerate(
            load(s / "beam-m3-2026-12-17/data" / scope / "blind.json"), 1
        ):
            n = f"{scope}-{i}"
            query = bag(q["question"])
            for arm in READERS:
                key = f"{n}_{arm}_"
                if key + "clips" not in before:
                    continue
                orig = before[key + "clips"]
                keys = [k for k in pools[i - 1][arm] if k in orig]
                assert len(keys) == len(orig) and set(keys) == set(orig)
                scores = weights.copy()
                for w in query & scores.keys():
                    scores[w] += 6
                for mode in EXTRA:
                    ptr, size = allocate(bank, keys, query, terms, scores, mode)
                    assert ptr.keys() == orig.keys()
                    output[key + mode] = ptr
                    rows.append(
                        {
                            "name": n,
                            "arm": arm,
                            "method": mode,
                            "chars": size,
                            "turns": len(ptr),
                        }
                    )
    assert len(rows) == 1404
    (lab / "elastic.json").write_text(json.dumps(output, separators=(",", ":")))
    save(lab / "allocation.csv", rows)
    save(
        lab / "allocation-seal.csv",
        [
            {"file": f, "sha256": sha(lab / f)}
            for f in ("elastic.json", "allocation.csv")
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
