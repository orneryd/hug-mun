"""Score frozen user-turn addresses, never the truth of claims or answer quality."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from dialogue_pack import chats
from dual_pack import sources
from measure import save
from reader import load
from temporal_overlay import FIXES, correct

ARMS = ("base", "wide", "guided", "tie")


def check(row, known):
    for arm in (*ARMS, "held"):
        ids = [] if row[arm] is None else row[arm]
        assert isinstance(ids, list) and len(set(ids)) == len(ids)
        assert set(ids) <= known
        row[arm] = ids
    assert set(row["base"]) == set(row["tie"])
    n = len(row["base"])
    cut = row["before"]
    assert row["base"] == row["wide"][:n] == row["guided"][:n]
    assert n <= cut <= len(row["guided"])
    assert set(row["guided"][:cut]) <= set(row["wide"])
    assert 0 <= cut - n <= row["reached"] <= cut
    held = set(row["held"])
    assert held <= set(row["guided"])
    pairs = [] if row["pairs"] is None else row["pairs"]
    assert isinstance(pairs, list)
    assert all(isinstance(p, list) and len(p) == len(set(p)) == 2 for p in pairs)
    assert held == {k for p in pairs for k in p}
    assert set(row["guided"][cut:]) <= held
    return held, pairs


def measure(counts, row, held, pairs, status, users):
    counts[status] += 1
    counts["questions"] += 1
    counts["usable"] += bool(users)
    cut = row["before"]
    counts["no_path"] += row["reached"] == 0
    counts["no_extra"] += cut == len(row["base"])
    counts["before"] += cut
    counts["complete_before"] += bool(users and users.issubset(row["guided"][:cut]))
    counts["with_pair"] += bool(pairs)
    counts["usable_with_pair"] += bool(users and pairs)
    counts["held_cited"] += bool(held & users)
    counts["both_cited"] += any(set(p) <= users for p in pairs)
    for arm in ARMS:
        hits = row[arm]
        counts[arm, "total"] += len(hits)
        counts[arm, "complete"] += bool(users and users.issubset(hits))
        counts[arm, "first"] += bool(hits and hits[0] in users)
    before, after = row["base"][0] in users, row["tie"][0] in users
    counts["gain"] += after and not before
    counts["loss"] += before and not after


def score(s, out):
    if not __debug__:
        raise RuntimeError("Scoring requires validation checks")
    frozen = {}
    with (out / "results.jsonl").open() as records:
        for line in records:
            record = json.loads(line)
            assert record["scope"] not in frozen and len(record["answers"]) == 20
            frozen[record["scope"]] = record["answers"]
    assert len(frozen) == 100
    totals = defaultdict(Counter)
    changes = []
    for scope, turns, labels in chats(s, True):
        index = defaultdict(list)
        known = set()
        for i, turn in enumerate(turns, 1):
            if turn["role"] == "user":
                known.add(f"u{i}")
                index[turn["id"]].append(f"u{i}")
            else:
                index[turn["id"]].append(f"a{i}")
        original = ast.literal_eval(labels)
        overlay = load(s / "event-spans-v1/corrected" / scope / "rubrics.json")
        folder = s / "beam-m3-2026-12-17/data" / scope
        blind = load(folder / "blind.json")
        rankings = load(folder / "rankings.json")
        assert list(original) == list(overlay) and len(original) == 10
        tasks = [
            (cat, i, question, overlay[cat][i - 1])
            for cat, items in original.items()
            for i, question in enumerate(items, 1)
        ]
        for (cat, i, q, alt), query, rank, row in zip(
            tasks, blind, rankings, frozen.pop(scope), strict=True
        ):
            assert row["base"] == rank["porter-hybrid-24"]
            held, pairs = check(row, known)
            assert len(overlay[cat]) == len(original[cat]) == 2
            assert q["question"] == query["question"] == alt["question"]
            assert q.get("source_chat_ids") == alt.get("source_chat_ids")
            key = (scope, i)
            if cat == "temporal_reasoning" and key in FIXES:
                assert alt == correct(key, q, turns) and q != alt
                changes.append({"scope": scope, "question": i, "changed_source_ids": 0})
            else:
                assert q == alt
            for version, probe in (("original", q), ("corrected", alt)):
                status, users = sources(probe.get("source_chat_ids"), index)
                for group in (cat, "all"):
                    measure(totals[version, group], row, held, pairs, status, users)
    assert not frozen and len(changes) == len(FIXES)
    coverage, diagnostics, mapping = [], [], []
    for (version, cat), c in sorted(totals.items()):
        assert c == totals["original", cat]
        n, m = c["questions"], c["usable"]
        if cat == "all":
            assert (n, m) == (2000, 1444)
        assert c["tie", "first"] - c["base", "first"] == c["gain"] - c["loss"]
        group = {"version": version, "category": cat, "questions": n, "usable": m}
        missing = ("absent", "empty", "missing", "ambiguous", "nonuser")
        rejected = {k: c[k] for k in missing}
        assert m == c["valid"] and sum(rejected.values()) + m == n
        mapping.append({**group, **rejected})
        for arm in ARMS:
            coverage.append(
                dict(
                    **group,
                    method=arm,
                    complete=c[arm, "complete"],
                    mean_sources=c[arm, "total"] / n,
                    hit_at_1=c[arm, "first"],
                    hit_rate_at_1=c[arm, "first"] / m if m else "",
                    first_gained=c["gain"] if arm == "tie" else "",
                    first_lost=c["loss"] if arm == "tie" else "",
                )
            )
        diagnostics.append(
            dict(
                **group,
                no_guided_hit=c["no_path"],
                no_new_guided_source=c["no_extra"],
                mean_sources_before_disputes=c["before"] / n,
                complete_before_disputes=c["complete_before"],
                added_sources_from_disputes=c["guided", "total"] - c["before"],
                completed_by_disputes=c["guided", "complete"] - c["complete_before"],
                with_pair=c["with_pair"],
                usable_with_pair=c["usable_with_pair"],
                any_held_cited=c["held_cited"],
                both_in_one_pair_cited=c["both_cited"],
                fraction_of_usable=c["both_cited"] / m if m else "",
            )
        )
    save(out / "coverage.csv", coverage)
    save(out / "held.csv", diagnostics)
    save(out / "overlay.csv", changes)
    save(out / "mapping.csv", mapping)


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
