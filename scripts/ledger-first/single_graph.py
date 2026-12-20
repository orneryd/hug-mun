"""Persist provisional sentence pointers. No rubric or answer keys here."""

import json
import sys
from collections import defaultdict
from pathlib import Path

from clauses import csv_rows
from client import DB
from identity_slots_dates import verify
from measure import save, sha
from reader import load
from single_event import STUDY, pick
from timeline_axes_graph import graph, permutation

MODES = ("parent", "rank", "single")


def link(notes, base, out):
    verify(notes, out, "inputs-lock.csv", STUDY)
    assert sha(out / "reader.csv") == sha(notes / STUDY / "reader.csv")
    outputs = {}
    for r in csv_rows(out / "reader.csv"):
        f = out / "answers" / (r["request"] + ".json")
        assert sha(f) == r["sha"]
        a = load(f)
        assert a["request"] == r["request"]
        outputs[a["request"]] = a["text"], a["finish"]
    reports = csv_rows(notes / "temporal-agreement/reports.csv")
    times = {i: int(r["received"]) for i, r in enumerate(reports, 1)}
    views = load(out / "relations.json")
    groups = defaultdict(list)
    checks = []
    limits = {}
    for name, j, old, opts, h in load(out / "items.json"):
        letter, finish = outputs[h] if h else ("", "absent")
        selected = pick(opts, letter, finish)
        assert j == len(groups[name]) and bool(h) == bool(opts)
        groups[name].append((old[:1], opts[:1], [selected] if selected else []))
        if name in views:
            cut = views[name]["cut"]
        else:
            scope = name.rsplit("-", 1)[0]
            if scope not in limits:
                limits[scope] = max(
                    map(int, load(base / "graph" / (scope + ".json"))[1])
                )
            cut = limits[scope]
        menu = [
            [t, a, b, times[t] if name in views else t] for t, a, b, _ in sorted(opts)
        ]
        index = (
            ord(letter) - 64
            if len(letter) == 1 and letter in "ABC" and finish == "stop"
            else 0
        )
        checks.append([menu, [cut, [index, [] if not selected else selected[:3]]]])
    records = []
    series = []
    results = []
    for name, lines in groups.items():
        if name in views:
            view = views[name]
            flags = view["visible"]
            stage, i = name.split("-")
            assert len(lines) == 1 and i not in flags
            row = {
                "stage": stage,
                "report": i,
                "cut": view["cut"],
                "available": len(flags),
                "vehicle": view["vehicle"],
                "history": next(iter(sorted(k for k in flags if flags[k] == "1")), ""),
            }
            for mode, choice in zip(MODES, lines[0], strict=True):
                k = f"r{choice[0][0]:02}" if choice else ""
                row[mode] = k
                row[mode + "_safe"] = k if k and flags[k] == "1" else ""
            results.append(row)
            continue
        for m, mode in enumerate(MODES):
            keys = []
            for j, line in enumerate(lines):
                if line[m]:
                    t, a, b, _ = line[m][0]
                    keys.append([t, a])
                    records.append(
                        {
                            "id": len(records),
                            "series": len(series),
                            "idx": j,
                            "turn": t,
                            "lo": a,
                            "hi": b,
                            "rank": t,
                            "offset": a,
                        }
                    )
                else:
                    keys.append([0, 0])
            series.append((name, mode, keys))
    assert len(results) == 36 and len(series) == 234 * len(MODES)
    with DB(base / "probe", out / "links.log") as db:
        indices = graph(db, records)
    orders = []
    permutations = []
    for i, (name, mode, keys) in enumerate(series):
        order = permutation(len(keys), indices[i])
        permutations.append([keys, order])
        orders.append(
            {
                "name": name,
                "mode": mode,
                "assigned": len(indices[i]),
                "order": " ".join(map(str, order)),
            }
        )
    save(out / "orders.csv", orders)
    save(out / "report-links.csv", results)
    for f, rows in (("decisions", checks), ("permutations", permutations)):
        (out / (f + ".jsonl")).write_text(
            "".join(json.dumps(row) + "\n" for row in rows)
        )
    save(
        out / "lock.csv",
        [
            {"file": f, "sha256": sha(out / f)}
            for f in (
                "reader.csv",
                "orders.csv",
                "report-links.csv",
                "decisions.jsonl",
                "permutations.jsonl",
            )
        ],
    )


if __name__ == "__main__":
    link(*map(Path, sys.argv[1:]))
