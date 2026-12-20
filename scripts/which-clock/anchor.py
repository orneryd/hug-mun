"""Frozen answer proposals. Find four complete supporting statements."""

import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from clauses import csv_rows
from four import pick
from identity_slots_dates import verify
from intact_score import paired
from joint_assignment_citations import measure
from measure import save, sha
from packet import bank_for, checks
from reader import load
from repeat import unpack
from span_read import inputs
from timeline_axes import keywords
from window_pack import matrix


def options(bank, rows):
    seen = set()
    complete = []
    union = defaultdict(set)
    for k, j, l, h in rows:
        t = bank[k][j][2]
        if l or h != len(t):
            continue
        terms = keywords(t)
        union[k].update(terms)
        if t not in seen:
            seen.add(t)
            complete.append(([k, j, l, h], terms))
    return complete, union


def diversify(cache, w, dense):
    complete, union = cache
    pos = {
        k: i for i, k in enumerate(sorted(union, key=lambda k: (-dense[k], int(k[1:]))))
    }
    support = {k: len(w & t) for k, t in union.items()}
    lex = sorted(
        [(r, len(w & t) / math.sqrt(4 + len(t))) for r, t in complete],
        key=lambda a: -a[1],
    )

    def vote(e):
        i, (row, score) = e
        return (1 / (61 + i) if score else 0) + 1 / (61 + pos[row[0]])

    def different(l):
        picked = {}
        for _, (row, _) in sorted(enumerate(l), key=vote, reverse=True):
            picked.setdefault(row[0], row)
            if len(picked) == 4:
                break
        return list(picked.values())

    return different(lex), different(
        sorted(lex, key=lambda x: (-x[1], -support[x[0][0]]))
    )


def freeze(s, prior, notes, saved, out):
    verify(notes, prior, "seal.csv", "preserve-paths")
    for folder in ("ground", "lines"):
        verify(notes, saved / folder, "inputs.csv", "event-equivalence/" + folder)
    assert sha(saved / "lines/vectors.npy") == next(
        r["sha256"]
        for r in csv_rows(notes / "event-equivalence/models.csv")
        if r["file"] == "lines/vectors.npy"
    )
    vectors = dict(
        zip(
            (v[0] for v in load(saved / "lines/text.json")),
            np.load(saved / "lines/vectors.npy"),
            strict=True,
        )
    )
    graphs, _ = checks(notes)
    by = defaultdict(dict)
    texts = load(saved / "ground/text.json")
    for row in load(saved / "ground/rows.json"):
        by[row["name"]][row["i"]] = texts[row["ab"]][1]
    result = []
    for scope, docs, _, _ in inputs(s, notes):
        bank = bank_for(s / "event-spans-v1", scope, graphs[scope])
        pages = load(prior / "pack" / (scope + ".json"))
        with np.load(matrix(s, scope)) as data:
            vec = data["a"][: len(docs)]
        for name, rec in pages.items():
            if name not in by:
                continue
            for arm in ("prior", "Pair", "flat"):
                assert unpack(bank, rec[arm])[0] <= 32000
                rows = rec[arm]["rows"]
                cache = options(bank, rows)
                for i, t in by[name].items():
                    dense = dict(zip(docs, np.round(vec @ vectors[t], 6), strict=True))
                    w = keywords(t)
                    lex, _, rrf, _ = pick(bank, rows, w, dense, dense)
                    unique, context = diversify(cache, w, dense)
                    result.append(
                        [
                            name,
                            i,
                            arm,
                            {
                                "lex": lex,
                                "rrf": rrf,
                                "unique": unique,
                                "context": context,
                            },
                        ]
                    )
    path = out / "anchors.json"
    path.write_text(json.dumps(result))
    save(out / "anchor-seal.csv", [{"file": path.name, "sha256": sha(path)}])


def score(s, notes, out):
    from equivalence_score import historic
    from role_match_score import records

    assert sha(out / "anchors.json") == csv_rows(out / "anchor-seal.csv")[0]["sha256"]
    picks = {(n, i, arm): v for n, i, arm, v in load(out / "anchors.json")}
    old = {
        (r["name"], int(r["i"])): r
        for r in csv_rows(notes / "event-equivalence/four-detail.csv")
        if r["arm"] == "prior"
    }
    labels, _ = historic(s, notes)
    pos = defaultdict(dict)
    for (name, i, j), (yes, _) in labels.items():
        if yes:
            pos[name][i] = j
    counts = defaultdict(dict)
    for n, _, width, _, _, bank, _, groups, ref in records(
        s, s / "event-spans-v1", s / "selective-open-v1/trial"
    ):
        if width != 192 or groups is None:
            continue
        for i, j in pos[n].items():
            hist = old.pop((n, i))
            for arm in ("prior", "Pair", "flat"):
                for mode, selected in picks[n, i, arm].items():
                    hits = [
                        measure(
                            groups,
                            [ref[j]],
                            {k: [keywords(bank[k][idx][2][l:h])]},
                            True,
                        )[1]
                        for k, idx, l, h in selected
                    ]
                    for unit, value in (
                        ("one", hits[0] if hits else 0),
                        ("any", max(hits, default=0)),
                    ):
                        if arm == "prior" and mode in ("lex", "rrf"):
                            assert value == int(
                                hist[
                                    ("lexical" if mode == "lex" else "answer")
                                    + "_"
                                    + unit
                                ]
                            )
                        counts[arm, mode, unit][n + "." + str(i)] = value
    assert not old
    rows = []
    for (a, m, u), v in counts.items():
        assert len(v) == 198
        rows.append(
            dict(
                arm=a,
                method=m,
                unit=u,
                hits=sum(v.values()),
                **paired({n: (counts[a, "rrf", u][n], y) for n, y in v.items()}),
            )
        )
    save(out / "anchors.csv", rows)
    save(
        out / "versus.csv",
        [
            dict(
                arm=a,
                unit=u,
                **paired({n: (counts["prior", "rrf", u][n], y) for n, y in v.items()}),
            )
            for (a, m, u), v in counts.items()
            if m == "rrf" and a != "prior"
        ],
    )


if __name__ == "__main__":
    s, prior, notes, saved, out = map(Path, sys.argv[1:])
    freeze(s, prior, notes, saved, out)
    score(s, notes, out)
