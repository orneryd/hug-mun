"""Exploratory second pass. Bound the role signal and measure missing observations."""

import json
import math
import sys
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

from action_windows_revision import mask
from action_windows_tracks import conflicts, domains, inputs, worlds
from clauses import csv_rows
from identity_slots_dates import verify
from measure import save, sha
from reader import load
from role_match import frame_score, local_frames, order
from role_match_graph import read_cache
from role_match_inputs import STUDY, bundles
from timeline_axes import index, keywords

EXTRA = ("small", "prior", "near")
DIRECT = "hybrid"


def candidates(text, hits, lengths, idf, ranks):
    """Lexical and hybrid components for the unchanged two-word shortlist."""
    weights = Counter()
    count = Counter()
    for w in sorted(keywords(text)):
        for addr in hits[w]:
            weights[addr] += idf[w]
            count[addr] += 1
    eligible = {k for k, v in count.items() if v >= 2}
    return {
        (t, j): (
            weights[t, j] / math.sqrt(8 + lengths[t, j]),
            1 / math.sqrt(ranks[t]) if t in ranks else 0,
        )
        for t, j in eligible
    }


def boost(mat, queries, parsed, positions, ranks, speaker=True):
    bank = {int(k[1:]): v for k, v in mat.items()}
    hits, lengths, idf = index(bank, {w for q in queries for w in keywords(q)})
    frames = local_frames(mat, parsed)
    result = {m: [] for m in ("lexical", *EXTRA)}
    for text in queries:
        eligible = candidates(text, hits, lengths, idf, ranks)
        occupied = {positions[t] for t, _ in eligible}
        scores = {m: {} for m in result}
        for addr in eligible:
            t = addr[0]
            base, prior = eligible[addr]
            factor = frame_score(parsed[text][1], frames[addr], speaker)[0] / 16
            close = any(positions[t] + i in occupied for i in (-3, -2, -1, 1, 2, 3))
            scores["lexical"][addr] = base
            scores["small"][addr] = base + factor
            scores["prior"][addr] = base + prior
            scores["near"][addr] = base + prior + factor + 0.25 * int(close)
        for m in scores:
            result[m].append(order(scores[m])[:3])
    return result


def separate(paths, ids, tags):
    """Smallest nonadaptive set of (report, character) tests distinguishing vehicle tuples."""
    assignments = sorted({tuple(w[i][0] for i in ids) for w in paths})
    bytime = defaultdict(set)
    for w in paths:
        bytime[tuple(w[i][1] for i in ids)].add(tuple(w[i][0] for i in ids))
    columns = {}
    for j, i in enumerate(ids):
        for k in range(len(tags[assignments[0][j]])):
            values = tuple(tags[a[j]][k] for a in assignments)
            if len(set(values)) > 1:
                columns[i, k] = values

    def unique(selected):
        return len(
            {tuple(columns[c][r] for c in selected) for r in range(len(assignments))}
        ) == len(assignments)

    for n in range(len(columns) + 1):
        for subset in combinations(columns, n):
            if unique(subset):
                return (
                    len(assignments),
                    len(bytime),
                    max(map(len, bytime.values())),
                    subset,
                )
    raise ValueError("indistinguishable tags")


def reports(notes, base, windows, out, parsed):
    items, spec, roads, rows = inputs(notes, windows)
    for i, row in items.items():
        row["pattern"] = mask(row["pattern"], rows[i]["text"])
    bad = conflicts(items, roads, base, out)
    old = csv_rows(out / "reports-run.csv")
    keys = {x["id"]: i for i, x in items.items()}
    records = []
    final = max(int(x["cut"]) for x in old)
    for cut in sorted({int(x["cut"]) for x in old}):
        pool = domains(items, spec["anchors"], roads, cut)
        paths = list(worlds(pool, bad, 0))
        assert paths
        for r in old:
            if int(r["cut"]) != cut:
                continue
            i = keys[r["report"]]
            mat = {
                f"u{j}": [(0, len(rows[j]["text"]), rows[j]["text"])]
                for j in pool
                if j != i
            }
            choices = boost(
                mat, [rows[i]["text"]], parsed, {j: j for j in pool}, {}, False
            )
            x = {}
            for m, options in choices.items():
                selected = [t for t, _ in options[0]]
                x[m] = rows[selected[0]]["id"] if selected else ""
                x[m + "_safe"] = next(
                    (
                        rows[j]["id"]
                        for j in selected
                        if all(w[i][0] == w[j][0] for w in paths)
                    ),
                    "",
                )
            assert all(r[k] == x[k] for k in ("lexical", "lexical_safe"))
            records.append({**r, **x})
        if cut == final:
            tags = {v: t for v, t, _, _, seen in spec["anchors"] if seen <= cut}
            ids = sorted(pool)
            n, t, m, tests = separate(paths, ids, tags)
            save(
                out / "information.csv",
                [
                    {
                        "worlds": len(paths),
                        "identities": n,
                        "times": t,
                        "worst_timed": m,
                        "minimum": len(tests),
                        "tests": " ".join(f"{rows[i]['id']}.{k + 1}" for i, k in tests),
                    }
                ],
            )
    save(out / "reports-expanded.csv", records)


def run(s, notes, base, axes, packets, windows, out):
    verify(notes, out, "seal.csv", STUDY)
    parsed = read_cache(out)
    reports(notes, base, windows, out, parsed)
    original = load(out / "choices.json")
    choices = {}
    for scope, views in bundles(s, notes, base, axes, packets):
        pos = {
            int(t): i for i, t in enumerate(load(base / "graph" / (scope + ".json"))[1])
        }
        prior = load(s / "beam-m3-2026-12-17/data" / scope / "blind.json")
        for key, (q, draft, mat) in views.items():
            item = prior[int(key.rsplit("_", 1)[0].rsplit("-", 1)[1]) - 1]
            assert item["question"] == q and len(item["ranks"]) <= 24
            ranks = {int(k[1:]): j for j, k in enumerate(item["ranks"], 1)}
            picks = boost(mat, [q, *draft], parsed, pos, ranks)
            assert picks.pop("lexical") == original[key]["lexical"]
            picks[DIRECT] = [[[t, 0] for t in ranks if "u" + str(t) in mat][:3]]
            choices[key] = picks
    assert len(choices) == 4000
    (out / "extra.json").write_text(json.dumps(choices, separators=(",", ":")))
    save(
        out / "extra-seal.csv",
        [
            {"file": f, "sha256": sha(out / f)}
            for f in ("extra.json", "reports-expanded.csv", "information.csv")
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
