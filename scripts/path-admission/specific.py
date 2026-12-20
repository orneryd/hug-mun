"""Explore rarity weighting with identical packets and historical answer lines."""

import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from clauses import csv_rows
from identity_slots_dates import verify
from intact_score import paired
from joint_assignment_citations import measure
from measure import save, sha
from packet import bank_for, checks
from reader import load
from role_match_score import records
from span_read import inputs
from timeline_axes import keywords
from window_pack import matrix

METHODS = ("word", "word_dense", "idf", "idf_dense", "numbers", "numbers_dense")


def numbers(text):
    return {
        ("#" + x)
        for x in re.findall(r"\b\d+(?:\.\d+)?\b", text)
        if x not in keywords(text)
    }


def weight(bags, want):
    size = len(bags)
    count = Counter(w for ws in bags for w in ws if w in want)
    mean = sum(map(len, bags)) / size or 1
    boost = {w: math.log((size + 1) / (n + 0.5)) for w, n in count.items()}
    return [
        math.fsum(boost[w] for w in sorted(ws & want))
        * 2.2
        / (1 + 1.2 * (0.25 + 0.75 * len(ws) / mean))
        for ws in bags
    ]


def pick(bank, rows, text, dense):
    unique = {}
    for k, i, l, h in rows:
        t = bank[k][i][2]
        if not l and len(t) == h:
            unique.setdefault(t, [k, i, l, h])
    keys = list(unique.values())
    ids = {p[0] for p in keys}
    order = sorted(ids, key=lambda k: (-dense[k], int(k[1:])))
    ranks = {k: j for j, k in enumerate(order)}
    ws = [keywords(t) for t in unique]
    q = keywords(text)
    full = [w | numbers(t) for w, t in zip(ws, unique, strict=True)]
    out = []
    for scores in (
        [len(x & q) / math.sqrt(4 + len(x)) for x in ws],
        weight(ws, q),
        weight(full, q | numbers(text)),
    ):
        first = sorted(range(len(ws)), key=lambda j: -scores[j])
        out.append([keys[j] for j in first if scores[j]][:4])
        fusion = [
            (1 / (61 + i) if scores[j] else 0) + 1 / (61 + ranks[keys[j][0]])
            for i, j in enumerate(first)
        ]
        out.append(
            [
                keys[first[i]]
                for i in sorted(range(len(first)), key=lambda j: -fusion[j])[:4]
            ]
        )
    return out


def run(s, saved, notes, out):
    verify(notes, saved, "four-seal.csv", "event-equivalence")
    verify(notes, saved / "beam", "seal.csv", "chain-gaps")
    for kind in ("lines", "ground"):
        verify(notes, saved / kind, "inputs.csv", "event-equivalence/" + kind)
    assert sha(saved / "lines/vectors.npy") == next(
        r["sha256"]
        for r in csv_rows(notes / "event-equivalence/models.csv")
        if r["file"] == "lines/vectors.npy"
    )
    vectors = dict(
        zip(
            (p[0] for p in load(saved / "lines/text.json")),
            np.load(saved / "lines/vectors.npy"),
            strict=True,
        )
    )
    old = {(name, i, arm): offers for name, i, arm, offers in load(saved / "four.json")}
    graphs, _ = checks(notes)
    pairs = load(saved / "ground/text.json")
    by = defaultdict(dict)
    for r in load(saved / "ground/rows.json"):
        by[r["name"]][r["i"]] = pairs[r["ab"]][1]
    results = []
    for scope, docs, qs, _ in inputs(s, notes):
        bank = bank_for(s / "event-spans-v1", scope, graphs[scope])
        pages = load(saved / "beam/pack" / (scope + ".json"))
        with np.load(matrix(s, scope)) as data:
            vec = data["a"]
        for n in range(1, len(qs) + 1):
            name = f"{scope}-{n}"
            for i, t in by[name].items():
                a = dict(
                    zip(docs, np.round(vec[: len(docs)] @ vectors[t], 6), strict=True)
                )
                for arm in ("prior", "direct"):
                    offers = pick(bank, pages[name][arm]["rows"], t, a)
                    previous = old.pop((name, i, arm))
                    assert offers[0] == previous[0] and offers[1] == previous[2]
                    results.append([name, i, arm, offers])
    assert not old and len(results) == 4234
    (out / "specific.json").write_text(json.dumps(results))
    save(
        out / "specific-seal.csv",
        [{"file": "specific.json", "sha256": sha(out / "specific.json")}],
    )


def grade(s, saved, notes, out):
    verify(notes, out, "specific-seal.csv", "path-admission")
    decisions = {(n, i, m): r for n, i, m, r in load(out / "specific.json")}
    expected = {
        (r["name"], int(r["i"]), r["arm"]): r
        for r in csv_rows(notes / "event-equivalence/four-detail.csv")
    }
    pos = defaultdict(dict)
    for r in csv_rows(saved / "matched.csv"):
        pos[r["name"]][int(r["i"])] = int(r["j"])
    rows = []
    for name, _, width, _, _, bank, _, groups, ref in records(
        s, s / "event-spans-v1", s / "selective-open-v1/trial"
    ):
        if width != 192 or groups is None:
            continue
        for arm in ("prior", "direct"):
            for i, j in pos[name].items():
                key = name, i, arm
                row = {"name": name, "i": i, "arm": arm}
                for m, options in zip(METHODS, decisions[key], strict=True):
                    flag = [
                        measure(
                            groups, [ref[j]], {k: [keywords(bank[k][a][2][l:h])]}, True
                        )[1]
                        for k, a, l, h in options
                    ]
                    row[m + "_one"] = flag[0]
                    row[m + "_any"] = max(flag)
                for unit in ("one", "any"):
                    assert (
                        int(expected[key]["answer_" + unit])
                        == row["word_dense_" + unit]
                    )
                rows.append(row)
    assert len(rows) == 396
    save(out / "specific-lines.csv", rows)
    result = []
    for arm in ("prior", "direct"):
        for unit in ("one", "any"):
            for m in METHODS:
                data = {
                    r["name"] + "." + str(r["i"]): (
                        r["word_dense_" + unit],
                        r[m + "_" + unit],
                    )
                    for r in rows
                    if r["arm"] == arm
                }
                assert len(data) == 198
                result.append(
                    dict(
                        arm=arm,
                        unit=unit,
                        method=m,
                        hits=sum(y for _, y in data.values()),
                        **paired(data),
                    )
                )
    save(out / "specific.csv", result)


if __name__ == "__main__":
    {"run": run, "grade": grade}[sys.argv[1]](*map(Path, sys.argv[2:]))
