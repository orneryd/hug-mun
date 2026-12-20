"""Post-lock coverage diagnostics. No results are returned to the BEAM reader."""

import json
import sys
from collections import defaultdict
from pathlib import Path

from action_dials import AXES, STUDY, actions
from clauses import csv_rows
from identity_slots_dates import verify
from inventory_gap import locate
from measure import save, sha
from reader import load
from role_match_score import records, report_scores
from timeline_axes import keywords


def union_rank(eligible, ranked):
    return list(dict.fromkeys([k for k in ranked if k in eligible] + list(eligible)))


def graph_first(notes, out, study=STUDY):
    verify(notes, out, "report-lock.csv", study)
    rows = csv_rows(out / "report-links.csv")
    views = load(out / "relations.json")
    times = {
        r["id"]: int(r["received"])
        for r in csv_rows(notes / "temporal-agreement/reports.csv")
    }
    decisions = [json.loads(s) for s in (out / "links.jsonl").read_text().splitlines()]
    checks = []
    for row, (picked, ranked) in zip(rows, decisions, strict=True):
        flags = views[row["stage"] + "-" + row["report"]]["visible"]
        assert int(row["filtered"][1:] or 0) == picked
        eligible = sorted(
            (k for k, v in flags.items() if v == "1"), key=lambda k: (times[k], k)
        )
        keys = [f"r{i:02}" for i, _ in ranked]
        assert all(
            int(flags[k] == "1") == b for k, (_, b) in zip(keys, ranked, strict=True)
        )
        union = union_rank(eligible, keys)
        top = next(iter(union), "")
        assert not picked or top == row["filtered"]
        row["union"] = row["union_safe"] = top
        checks.append(
            [int(top[1:] or 0), [[int(k[1:]), int(flags[k] == "1")] for k in union]]
        )
    save(out / "union.csv", rows)
    (out / "union.jsonl").write_text("".join(json.dumps(x) + "\n" for x in checks))
    directory = out / "graph"
    directory.mkdir()
    (directory / "union.csv").write_bytes((out / "union.csv").read_bytes())
    report_scores(notes, directory, "union.csv", ("union",))


def reach(s, notes, base, packets, axes, out):
    verify(notes, out, "seal.csv", STUDY)
    assert sha(axes / "cases.json") == next(
        r["sha256"]
        for r in csv_rows(notes / AXES / "seal.csv")
        if r["file"] == "cases.json"
    )
    cases = load(axes / "cases.json")
    assert sha(out / "misses.csv") == sha(notes / STUDY / "misses.csv")
    missing = defaultdict(list)
    for r in csv_rows(out / "misses.csv"):
        missing[r["name"]].append((int(r["item"]), int(r["linked"])))
    result = []
    for name, _, width, _, _, bank, _, groups, targets in records(s, base, packets):
        if width != 192 or name not in missing:
            continue
        scope, num = name.rsplit("-", 1)
        question = load(s / "beam-m3-2026-12-17/data" / scope / "blind.json")[
            int(num) - 1
        ]["question"]
        lines = cases.get(name, {}).get("lines", [])
        parts = actions(question, lines)
        shown = load(out / "pack" / (scope + ".json"))[name]
        selected = {k for k, *_ in shown["linked"]}
        old = {k for k, *_ in shown["expanded"]}
        terms = {
            k: set().union(*(keywords(x[2]) for x in spans))
            for k, spans in bank.items()
        }
        any_hit = {
            k for k, words in terms.items() if any(len(words & p) >= 2 for p in parts)
        }
        keys = {
            "selected": selected,
            "prior": old,
            "terms": any_hit,
            "reachable": old | (any_hit if len(parts) > 1 else set()),
        }
        flags = {
            m: locate({k: bank[k] for k in ids}, groups, targets)
            for m, ids in keys.items()
        }
        for item, visible in missing.pop(name):
            row = {m: r[item - 1] for m, r in flags.items()}
            assert (
                visible <= row["selected"] <= row["reachable"]
                and row["prior"] <= row["reachable"]
            )
            result.append(
                {
                    "name": name,
                    "item": item,
                    "parts": len(parts),
                    "visible": visible,
                    **row,
                }
            )
    assert not missing and len(result) == 165
    save(out / "reach.csv", result)
    graph_first(notes, out)


if __name__ == "__main__":
    reach(*map(Path, sys.argv[1:]))
