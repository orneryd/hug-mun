"""Rank messages before choosing a constituent assertion. No reference terms."""

import json
import math
import sys
from collections import defaultdict
from pathlib import Path

from choice_ingest import split
from clauses import csv_rows
from identity_slots_dates import verify
from layout_reader import police
from measure import save, sha
from reader import load
from repeated_events import pack
from repeated_search import STUDY as PRIOR
from role_match import order
from role_match_boost import candidates
from timeline_axes import STUDY as AXES
from timeline_axes import index, keywords

ARMS = ("span", "two", "one")


def prepare(bank, queries):
    want = {w for line in queries for w in keywords(line)}
    idx = index(bank, want)
    sizes = {
        i: len({w for s in spans for w in keywords(s[2])}) for i, spans in bank.items()
    }
    return idx, sizes


def search(line, idx, sizes, ranks):
    baseline = candidates(line, *idx, ranks)
    result = {"span": order({k: a + b for k, (a, b) in baseline.items()})[:3]}
    hits, lengths, idf = idx
    local = defaultdict(list)
    total = defaultdict(set)
    for w in sorted(keywords(line)):
        for key in hits[w]:
            local[key].append(w)
            total[key[0]].add(w)
    for method, minimum in (("one", 1), ("two", 2)):
        best = {}
        for (t, a), words in local.items():
            if len(total[t]) < 2 or len(words) < minimum:
                continue
            score = sum(idf[w] for w in words) / math.sqrt(8 + lengths[t, a])
            best[t] = max(best.get(t, (-1, 0)), (score, -a))
        scores = {
            (t, -j): sum(idf[w] for w in sorted(total[t])) / math.sqrt(8 + sizes[t])
            + (1 / math.sqrt(ranks[t]) if t in ranks else 0)
            for t, (_, j) in best.items()
        }
        result[method] = order(scores)[:3]
    return result


def reports(notes, out):
    relations = load(out / "relations.json")
    records = []
    for name, options, data in police(notes):
        stage, i = name.split("-")
        values = relations[name]["visible"]
        assert set(values) == set(options.values())
        texts = {int(options[c][1:]): t for c, t in data["candidates"].items()}
        assert (
            sum(len(v) + 16 for v in texts.values()) + len(data["target"]) + 16 <= 16000
        )
        bank = {
            t: [(x["start"], x["end"], x["text"]) for x in split(t, raw)]
            for t, raw in sorted(texts.items())
        }
        query = data["target"]
        choices = search(query, *prepare(bank, [query]), {})
        agreed = sorted(j for j, v in values.items() if v == "1")
        row = {
            "stage": stage,
            "report": i,
            "cut": relations[name]["cut"],
            "available": len(texts),
            "vehicle": relations[name]["vehicle"],
            "history": next(iter(agreed), ""),
        }
        for m in ARMS:
            one = choices[m][:1]
            pick = f"r{one[0][0]:02}" if one else ""
            row[m] = pick
            row[m + "_safe"] = pick if pick in agreed else ""
        records.append(row)
    save(out / "parent-reports.csv", records)


def run(s, notes, base, axes, layouts, out):
    verify(notes, layouts, "seal.csv", PRIOR)
    assert sha(axes / "cases.json") == next(
        r["sha256"]
        for r in csv_rows(notes / AXES / "seal.csv")
        if r["file"] == "cases.json"
    )
    known = load(layouts / "choices.json")
    hashes = {
        r["scope"]: r["sha"]
        for r in csv_rows(notes / "temporal-event-spans/graphs.csv")
    }
    cases = load(axes / "cases.json")
    grouped = defaultdict(list)
    for name in sorted(cases):
        grouped[name.rsplit("-", 1)[0]].append(name)
    results = {}
    totals = []
    for scope, names in grouped.items():
        file = base / "graph" / (scope + ".json")
        assert sha(file) == hashes[scope]
        raw = {int(k): v for k, v in load(file)[1].items()}
        bank = {"u" + str(k): v for k, v in raw.items()}
        blind = load(s / "beam-m3-2026-12-17/data" / scope / "blind.json")
        work = prepare(raw, [line for name in names for line in cases[name]["lines"]])
        for name in names:
            q = blind[int(name.rsplit("-", 1)[1]) - 1]
            ranks = {int(k[1:]): i for i, k in enumerate(q["ranks"], 1)}
            fixed = known[name + "_384"]["all"]
            lists = [search(line, *work, ranks) for line in cases[name]["lines"]]
            results[name] = {}
            for m in ARMS:
                options = [fixed[0], *[x[m] for x in lists]]
                packed, size, turns = pack(bank, options, 384)
                if m == "span":
                    assert packed == fixed
                totals.append(
                    {
                        "name": name,
                        "method": m,
                        "chars": size,
                        "turns": turns,
                        "excluded": sum(map(len, options)) - sum(map(len, packed)),
                    }
                )
                results[name][m] = packed[1:]
    assert len(results) == 234
    (out / "parent.json").write_text(json.dumps(results, sort_keys=True))
    save(out / "parent-budget.csv", totals)
    reports(notes, out)
    save(
        out / "parent-lock.csv",
        [
            {"file": f, "sha256": sha(out / f)}
            for f in ("parent.json", "parent-budget.csv", "parent-reports.csv")
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
