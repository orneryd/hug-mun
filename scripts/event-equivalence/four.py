"""Second-stage search in the exact packet using answer and question embeddings."""

import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from clauses import csv_rows
from identity_slots_dates import verify
from intact_score import paired
from joint_assignment_citations import measure
from measure import save, sha
from packet import bank_for, checks
from reader import load
from repeat import unpack
from role_match_score import records
from span_read import inputs
from timeline_axes import keywords
from window_pack import matrix

MODES = ("lexical", "question", "answer", "clipped")


def pick(bank, rows, words, q, a):
    complete = {}
    unique = {}
    for k, j, start, end in rows:
        text = bank[k][j][2]
        t = text[start:end]
        ws = keywords(t)
        entry = ([k, j, start, end], len(ws & words) / math.sqrt(4 + len(ws)))
        unique.setdefault(t, entry)
        if not start and end == len(text):
            complete.setdefault(t, entry)

    def select(pool, dense):
        by_text = sorted(pool.values(), key=lambda row: -row[1])
        if dense is None:
            return [r[0] for r in by_text if r[1]][:4]
        ranked = sorted(
            {r[0][0] for r in by_text}, key=lambda k: (-dense[k], int(k[1:]))
        )
        pos = {k: i for i, k in enumerate(ranked)}

        def value(entry):
            i, (row, score) = entry
            return (1 / (61 + i) if score else 0) + 1 / (61 + pos[row[0]])

        return [
            r[0] for _, r in sorted(enumerate(by_text), key=value, reverse=True)[:4]
        ]

    return [
        select(complete, None),
        select(complete, q),
        select(complete, a),
        select(unique, a),
    ]


def run(s, notes, prior, out):
    verify(notes, prior, "seal.csv", "chain-gaps")
    for kind in ("lines", "ground"):
        verify(notes, out / kind, "inputs.csv", "event-equivalence/" + kind)
    vectors = dict(
        zip(
            (p[0] for p in load(out / "lines/text.json")),
            np.load(out / "lines/vectors.npy"),
            strict=True,
        )
    )
    graphs, _ = checks(notes)
    pairs = load(out / "ground/text.json")
    by = defaultdict(dict)
    old = defaultdict(list)
    for row in load(out / "ground/rows.json"):
        n, i, m = row["name"], row["i"], row["arm"]
        by[n][i] = pairs[row["ab"]][1]
        old[n, i, m].append([row["turn"], row["span"]])
    results = []
    similarity = []
    for scope, docs, qs, sims in inputs(s, notes):
        bank = bank_for(s / "event-spans-v1", scope, graphs[scope])
        pages = load(prior / "pack" / (scope + ".json"))
        with np.load(matrix(s, scope)) as data:
            vec = data["a"]
        compatibility = float(vec[len(docs)] @ vectors[qs[0]["question"]])
        similarity.append({"name": scope, "cos": compatibility})
        for n, sim in enumerate(sims, 1):
            name = f"{scope}-{n}"
            q = dict(zip(docs, np.round(sim.astype(float), 6), strict=True))
            for i, t in by[name].items():
                v = vectors[t]
                a = dict(zip(docs, np.round(vec[: len(docs)] @ v, 6), strict=True))
                for arm in ("prior", "direct"):
                    rows = pages[name][arm]["rows"]
                    choices = pick(bank, rows, keywords(t), q, a)
                    assert [x[:2] for x in choices[0]] == old[name, i, arm]
                    results.append([name, i, arm, choices])
    assert len(results) == len(old)
    (out / "four.json").write_text(json.dumps(results))
    save(out / "vector-check.csv", similarity)
    save(
        out / "four-seal.csv", [{"file": "four.json", "sha256": sha(out / "four.json")}]
    )
    print(
        "question cosine",
        min(r["cos"] for r in similarity),
        np.median([r["cos"] for r in similarity]),
    )


def grade(s, notes, prior, out):
    verify(notes, out, "four-seal.csv", "event-equivalence")
    selected = {(n, i, m): choices for n, i, m, choices in load(out / "four.json")}
    positive = defaultdict(dict)
    for r in csv_rows(out / "matched.csv"):
        positive[r["name"]][int(r["i"])] = int(r["j"])
    detail = []
    last = None
    for name, _, width, _, _, bank, _, groups, ref in records(
        s, s / "event-spans-v1", s / "selective-open-v1/trial"
    ):
        if width != 192 or groups is None:
            continue
        scope = name.rsplit("-", 1)[0]
        if scope != last:
            pages = load(prior / "pack" / (scope + ".json"))
            last = scope
        for m in ("prior", "direct"):
            page = pages[name][m]
            unpack(bank, page)
            full = defaultdict(list)
            visible = defaultdict(list)
            for k, j, l, h in page["rows"]:
                text = bank[k][j][2]
                visible[k].append(keywords(text[l:h]))
                if l == 0 and len(text) == h:
                    full[k].append(keywords(text))
            for i, j in positive[name].items():
                record = {
                    "name": name,
                    "i": i,
                    "arm": m,
                    "visible": measure(groups, [ref[j]], visible, True)[1],
                    "whole": measure(groups, [ref[j]], full, True)[1],
                }
                for arm, picks in zip(MODES, selected[name, i, m], strict=True):
                    hits = [
                        measure(
                            groups,
                            [ref[j]],
                            {k: [keywords(bank[k][idx][2][l:h])]},
                            True,
                        )[1]
                        for k, idx, l, h in picks
                    ]
                    record[arm + "_one"] = hits[0]
                    record[arm + "_any"] = max(hits)
                detail.append(record)
    assert len(detail) == 396
    original = {
        (r["name"], int(r["line"]), r["arm"]): r
        for r in csv_rows(out / "retrieval.csv")
    }
    for r in detail:
        expected = original[r["name"], r["i"], r["arm"]]
        assert r["lexical_one"] == int(expected["lexical"]) and r["lexical_any"] == int(
            expected["four"]
        )
    save(out / "four-detail.csv", detail)
    totals = []
    for arm in ("prior", "direct"):
        part = [r for r in detail if r["arm"] == arm]
        for mode in MODES:
            for unit in ("one", "any"):
                data = {
                    r["name"] + "." + str(r["i"]): (
                        r["lexical_" + unit],
                        r[mode + "_" + unit],
                    )
                    for r in part
                }
                totals.append(
                    {
                        "arm": arm,
                        "mode": mode,
                        "unit": unit,
                        "visible": sum(r["visible"] for r in part),
                        "whole": sum(r["whole"] for r in part),
                        "hits": sum(b for a, b in data.values()),
                        **paired(data),
                    }
                )
    save(out / "four.csv", totals)


if __name__ == "__main__":
    {"run": run, "grade": grade}[sys.argv[1]](*map(Path, sys.argv[2:]))
