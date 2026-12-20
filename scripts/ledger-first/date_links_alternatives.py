"""Keep at most two distinct candidate pairs and measure retrieval only."""

import json
import sys
from itertools import product
from pathlib import Path

from clauses import csv_rows
from competing_audit import interval
from date_links_trial import NAME
from identity_slots_dates import verify
from measure import save, sha
from reader import digest, load
from recursive_reports import READERS, STUDY

MODES = ("single", "linked", "priority")


def windows(notes, prior, root):
    for r in csv_rows(notes / STUDY / "extended.csv"):
        assert sha(prior / r["file"]) == r["sha256"]
    hashes = {r["scope"]: r["sha"] for r in csv_rows(prior / "graphs.csv")}
    links = {
        (scope, t, lo, hi): len(xs)
        for scope, t, lo, hi, xs in load(root / "links.json")
    }
    stats = []
    for r in csv_rows(prior / "views.csv"):
        scope = r["scope"]
        path = prior / "graph" / (scope + ".json")
        view = prior / "view" / path.name
        assert sha(path) == hashes[scope] and sha(view) == r["sha"]
        graph = load(path)[1]
        data = load(view)
        assert len(data) == 20
        for arm in READERS:
            sizes = []
            counts = []
            for case in data:
                size, want, selected = case[arm]
                lines = []
                multi = 0
                for k, ids in selected.items():
                    for i in ids:
                        lo, hi, text, _, _, dates = graph[k[1:]][i]
                        lines.append(f"[{k}@{lo}:{hi}] {text}\n")
                        if len(dates) > 1:
                            assert links[scope, int(k[1:]), lo, hi] == len(dates)
                            multi += 1
                text = "".join(lines)
                assert len(text) == size <= 16000 and digest(text) == want
                sizes.append(size)
                counts.append(multi)
            stats.append(
                {
                    "scope": scope,
                    "arm": arm,
                    "windows": len(sizes),
                    "max_chars": max(sizes),
                    "with_multi": sum(bool(v) for v in counts),
                    "multi_spans": sum(counts),
                }
            )
    assert len(stats) == 200
    save(root / "windows.csv", stats)


def retain(first, second, common):
    return list(dict.fromkeys(p for p in (first, common, second) if p))[:2]


def run(s, notes, prior, root):
    for path, study in [(root, NAME), (root / "joint", NAME + "/joint")]:
        for file in ("seal.csv", "answer-seal.csv"):
            verify(notes, path, file, study)
        for file in ("scores.csv", "movement.csv", "clocks.csv"):
            assert sha(path / file) == sha(notes / study / file)
    windows(notes, prior, root)
    picks = {
        (r["name"], r["arm"], r["method"], r["policy"]): tuple(
            int(r[k]) for k in ("a", "b", "i", "j")
        )
        if int(r["allowed"])
        else None
        for r in csv_rows(root / "picks.csv")
    }
    choices = {}
    checks = []
    for raw in csv_rows(root / "joint/picks.csv"):
        if raw["method"] != "first" or raw["policy"] != "shared":
            continue
        n, arm = raw["name"], raw["arm"]
        common = (
            tuple(int(raw[k]) for k in ("a", "b", "i", "j"))
            if raw["a"] == raw["b"] and int(raw["allowed"])
            else None
        )
        for mode in MODES:
            method = "single" if mode == "single" else "disjoint"
            first, second = (
                picks[n, arm, "first", method],
                picks[n, arm, "qwen", method],
            )
            middle = common if mode == "priority" else None
            pair = retain(first, second, middle)
            checks.append([[v for v in (first, middle, second) if v], pair])
            choices[n, arm, mode] = pair
    assert len(choices) == 1200
    (root / "retained.json").write_text(json.dumps(checks))
    evaluate(s, notes, prior, root, choices)


def evaluate(s, notes, prior, root, choices):
    from attach_score import compatible, reference
    from report_answers import prepare
    from resolve_audit import labels

    refs = {n: (g, reference(q)) for n, q, _, g in labels(s / "beam-full-2026-12-17")}
    rows = []
    for name, arm, bank, _, _, _ in prepare(s, notes, prior, STUDY, READERS):
        groups, points = refs[name]
        if not groups:
            continue
        for mode in MODES:
            pairs = choices[name, arm, mode]
            hits = []
            for a, b, i, j in pairs:
                x, y = bank[a - 1], bank[b - 1]
                left, right = x["dates"][i - 1], y["dates"][j - 1]
                if (
                    x["turn"] in groups[0]
                    and y["turn"] in groups[1]
                    and compatible(left, points[0])
                    and compatible(right, points[1])
                ):
                    hits.append((a != b, bool(left[0] and right[0])))
            rows.append(
                {
                    "name": name,
                    "arm": arm,
                    "mode": mode,
                    "options": len(pairs),
                    "hit": int(bool(hits)),
                    "distinct": int(any(h[0] for h in hits)),
                    "years": int(any(h[1] for h in hits)),
                }
            )
    assert len(rows) == 1170
    save(root / "alternatives.csv", rows)
    totals = []
    for arm, mode in product(READERS, MODES):
        block = [r for r in rows if r["arm"] == arm and r["mode"] == mode]
        opt = sum(r["options"] == 2 for r in block)
        comp = interval(
            {
                r["name"]: r["hit"]
                for r in rows
                if r["arm"] == arm and r["mode"] == "single"
            },
            {r["name"]: r["hit"] for r in block},
        )
        totals.append(
            {
                "arm": arm,
                "mode": mode,
                "competing": opt,
                **{
                    k: sum(r[k] for r in block)
                    for k in ("options", "hit", "distinct", "years")
                },
                "miss": sum(not r["hit"] for r in block),
                **comp,
            }
        )
    save(root / "coverage.csv", totals)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
