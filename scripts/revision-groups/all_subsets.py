"""Evaluate exact minimal counterexamples against every withdrawal subset."""

import json
import sys
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

from action_windows_tracks import worlds
from identity_slots_dates import verify
from measure import save
from reader import load
from witness import conflicts, domains, inputs, mask

from check_history import peers
from withdrawals import minimal


def run(s, notes, out):
    verify(notes, out, "history-seal.csv", "revision-groups")
    items, spec, roads, texts = inputs(notes, s / "repeated-events-v1/windows")
    for i, r in items.items():
        r["pattern"] = mask(r["pattern"], texts[i]["text"])
    ids = {i: r["id"] for i, r in items.items()}
    eligible = sorted(r["id"] for r in items.values() if r["pattern"].strip("?"))
    assert len(eligible) == 14
    high = max(r["received"] for r in items.values())
    anchors = [
        x
        for x in spec["anchors"]
        if x[-1] <= min(r["received"] for r in items.values())
    ]
    bad = conflicts(items, roads, out / "vehicles/native", out)
    full = load(out / "recovered.json")["rev" + str(high)]
    pairs = sorted(peers(full))
    keys = {v: k for k, v in ids.items()}
    pool = domains(items, anchors, roads, high)
    # Compare the database travel exclusions to a separately constructed direct check.
    direct = {
        (i, j, t, u)
        for i, j in combinations(items, 2)
        for _, t, _ in pool[i]
        for _, u, _ in pool[j]
        if abs(t - u) < roads[items[i]["place"], items[j]["place"]]
    }
    assert direct == {
        (i, j, t, u)
        for i, j, t, u in bad
        if any(v[1] == t for v in pool[i]) and any(v[1] == u for v in pool[j])
    }
    witnesses = defaultdict(set)
    raw = []
    for w in worlds(pool, bad, len(eligible)):
        rejected = frozenset(ids[i] for i, x in w.items() if x[2])
        assert rejected <= set(eligible)
        diff = 0
        for rank, (a, b) in enumerate(pairs):
            if w[keys[a]][0] != w[keys[b]][0]:
                witnesses[a, b].add(rejected)
                diff |= 1 << rank
        raw.append((sum(1 << eligible.index(x) for x in rejected), diff))
    assert (0, 0) in raw
    cuts = []
    rules = []
    for rank, pair in enumerate(pairs):
        for test in sorted(minimal(witnesses[pair]), key=lambda r: (len(r), sorted(r))):
            assert test
            cuts.append((test, 1 << rank))
            rules.append(
                {
                    "a": pair[0],
                    "b": pair[1],
                    "count": len(test),
                    "withdrawn": " ".join(sorted(test)),
                }
            )
    save(out / "minimal.csv", rules)
    reference = [None] * (1 << len(eligible))
    summary = []
    examples = []
    for n in range(len(eligible) + 1):
        tally = Counter(
            {
                "subsets": 0,
                "invalid": 0,
                "single_missed": 0,
                "two_missed": 0,
                "indexed_missed": 0,
                "regressions": 0,
            }
        )
        for seq in combinations(eligible, n):
            changes = set(seq)
            removed = sum(1 << eligible.index(x) for x in seq)
            expected = 0
            for need, diff in raw:
                if need & ~removed == 0:
                    expected |= diff
            one = two = all_rules = 0
            for cause, bit in cuts:
                if cause <= changes:
                    all_rules |= bit
                    if len(cause) <= 2:
                        two |= bit
                    if len(cause) == 1:
                        one |= bit
            assert expected == all_rules
            reference[removed] = expected
            tally["subsets"] += 1
            tally["invalid"] += expected.bit_count()
            tally["single_missed"] += (one ^ expected).bit_count()
            tally["two_missed"] += (two ^ expected).bit_count()
            tally["indexed_missed"] += (all_rules ^ expected).bit_count()
            tally["regressions"] += one != expected
            if one != expected and len(examples) < 3:
                examples.append((seq, (one ^ expected).bit_count()))
        summary.append(
            {"withdrawals": n, "worlds": len(raw), "pairs": len(pairs), **tally}
        )
    assert sum(r["subsets"] for r in summary) == 2 ** len(eligible)
    save(out / "subsets.csv", summary)
    assert None not in reference
    (out / "decisions.json").write_text(json.dumps(reference, separators=(",", ":")))
    print(len(raw), Counter(r["count"] for r in rules), examples)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
