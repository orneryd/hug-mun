"""Freeze answers without consulting the evaluation labels."""

import json
import sys
from itertools import combinations, product
from pathlib import Path

from action_windows_tracks import worlds
from clauses import csv_rows
from event_year import alternatives, consensus
from event_year_trial import walk
from identity_slots_dates import verify
from measure import save, sha
from packet import bank_for, checks
from reader import load
from witness import conflicts, domains, inputs, mask

from local_reader import options
from lookup import ARMS, dates


def responses(root):
    path = root / "answers.jsonl"
    assert csv_rows(root / "answer-seal.csv") == [
        {"file": path.name, "sha256": sha(path)}
    ]
    answers = {}
    for line in path.read_text().splitlines():
        r = json.loads(line)
        key = r["name"], r["mode"]
        assert key not in answers and r["finish"] == "stop"
        answers[key] = r["response"]
    return answers


def choose(r, m, letters=None):
    if m == "source":
        if letters == "U":
            return []
        a, b = [ord(x) - 65 for x in letters.split()]
        if a == b or min(a, b) < 0 or max(a, b) >= len(r):
            return []
        return [r[a], r[b]]
    if m == "single":
        return r["choice"][m][:2]
    if m == "split":
        x, y = r["lanes"][0], r["lanes"][-1]
        return next(([a, b] for a, b in product(x, y) if a[0] != b[0]), [])
    return r["links"][r[m][0]] if r[m] else []


def calendar(s, notes, prior, out):
    answers = responses(out / "reader")
    graphs, _ = checks(notes)
    paths = {}
    decisions = {}
    for p in sorted((out / "lists").glob("*.json")):
        bank = bank_for(s / "event-spans-v1", p.stem, graphs[p.stem])
        for name, r in load(p).items():
            if not r["day"] or len(options(name, r)) < 2:
                continue
            raw = answers.pop((name, "gap"))
            obj = decisions[name] = {"gap": None if raw == "U" else int(raw)}
            for m in (*ARMS, "source"):
                pair = (
                    choose(options(name, r), m, answers.pop((name, m)))
                    if m == "source"
                    else choose(r, m)
                )
                if len(pair) < 2:
                    continue
                assert pair[0][0] != pair[1][0]
                ds = [dates(bank[k][j][2]) for k, j in pair]
                assert all(len(v) == 1 for v in ds)
                a, b = [list(v[0]) for v in ds]
                v = alternatives(a, b)
                idx = len(paths)
                obj[m] = {
                    "addresses": pair,
                    "years": bool(a[0] and b[0]),
                    "index": idx if v else None,
                }
                if v:
                    paths[idx] = v
    assert not answers
    values = walk(prior / "reports/vehiclesRun/vehicles/native", out, paths)
    for obj in decisions.values():
        for m, rec in obj.items():
            if m == "gap":
                continue
            rec["days"] = consensus(values.get(rec["index"], []))
    return decisions


def gaps(worlds, i, j):
    options = {abs(w[i][1] - w[j][1]) for w in worlds}
    assert options
    return sorted(options)


def fiction(s, notes, prior, out):
    answers = responses(out / "witnesses")
    items, spec, roads, texts = inputs(notes, s / "repeated-events-v1/windows")
    for i, r in items.items():
        r["pattern"] = mask(r["pattern"], texts[i]["text"])
    dest = out / "minutes"
    dest.mkdir()
    bad = conflicts(items, roads, prior / "reports/vehiclesRun/vehicles/native", dest)
    end = max(r["received"] for r in items.values())
    stages = (
        [("arrival", t) for t in sorted({r["received"] for r in items.values()})]
        + [("final", end)]
        + [
            (f"later{t}", t)
            for t in sorted({a[-1] for a in spec["anchors"] if a[-1] > end})
        ]
    )
    result = {}
    for stage, cut in stages:
        pool = domains(items, spec["anchors"], roads, cut)
        histories = list(worlds(pool, bad, 0))
        for i, j in combinations(sorted(pool), 2):
            a, b = items[i], items[j]
            if stage == "arrival" and max(a["received"], b["received"]) != cut:
                continue
            key = a["id"] + "-" + b["id"]
            if stage == "arrival":
                ans = answers.pop((key, "minutes"))
                raw = sorted(
                    {
                        abs(x - y)
                        for x in range(a["lo"], a["hi"] + 1)
                        for y in range(b["lo"], b["hi"] + 1)
                    }
                )
                result[key] = {
                    "direct": [] if ans == "U" else [int(ans)],
                    "windows": raw,
                    "pair": gaps(worlds({i: pool[i], j: pool[j]}, bad, 0), i, j),
                }
            result[key][stage] = gaps(histories, i, j)
    assert not answers and len(result) == 153
    return result


if __name__ == "__main__":
    s, notes, prior, out = map(Path, sys.argv[1:])
    verify(notes, out, "lists-seal.csv", "literal-evidence")
    obj = {
        "beam": calendar(s, notes, prior, out),
        "minutes": fiction(s, notes, prior, out),
    }
    path = out / "predictions.json"
    path.write_text(json.dumps(obj, sort_keys=True))
    save(
        out / "predictions-seal.csv",
        [
            {"file": str(f.relative_to(out)), "sha256": sha(f)}
            for f in [
                path,
                out / "reader/answers.jsonl",
                out / "witnesses/answers.jsonl",
            ]
        ],
    )
