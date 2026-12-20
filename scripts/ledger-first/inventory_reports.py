"""Fictional controls, separately scored at the end."""

import json
import math
import sys
from itertools import pairwise
from pathlib import Path

from clauses import csv_rows
from identity_slots_dates import verify
from layout_reader import police
from layout_reports import graph
from measure import save, sha
from reader import load
from role_match_score import report_scores
from source_inventory import STUDY, adjacent, lexical, split_terms, strongest, vocab
from span_read import get_graph
from timeline_axes import keywords

RULES = ("words", "neighbor", "filtered")


def choose(scores, keys, values, filter_first=False):
    options = [
        k
        for k, s in zip(keys, scores, strict=True)
        if s > 0 and (not filter_first or values[k] == "1")
    ]
    if not options:
        return ""
    ranking = dict(zip(keys, scores, strict=True))
    return max(options, key=ranking.get)


def build(notes, base, windows, out, peak=False, rank=None):
    graph(notes, base, windows, out)
    observations = csv_rows(notes / "temporal-agreement/reports.csv")
    docs = {
        "u" + str(i): (i, r["received"], r["text"], "")
        for i, r in enumerate(observations, 1)
    }
    expected = next(
        r["sha"]
        for r in csv_rows(notes / "temporal-event-spans/graphs.csv")
        if r["scope"] == "fiction"
    )
    original = get_graph(base, "fiction", docs, expected)
    positions = {r["id"]: "u" + str(i) for i, r in enumerate(observations, 1)}
    byid = {r["id"]: r for r in observations}
    views = load(out / "relations.json")
    rows = []
    decisions = []
    for name, options, data in police(notes):
        stage, i = name.split("-")
        view = views[name]
        values = view["visible"]
        visible = [r for r in observations if int(r["received"]) <= view["cut"]]
        cost = sum(len(r["text"]) + 16 for r in visible)
        assert cost <= 16000 and set(options.values()) == set(values)
        for r in visible:
            body = r["text"]
            assert all(
                body[a:b] == raw for a, b, raw, *_ in original[positions[r["id"]]]
            )
        keys = sorted(values, key=lambda k: (int(byid[k]["received"]), k))
        bank = {k: original[positions[k]] for k in keys}
        terms, idf = vocab(bank)
        base_scores = lexical(data["target"], terms.values(), idf)
        if peak:
            base_scores = strongest(keywords(data["target"]), split_terms(bank), idf)
        edges = [
            len(a & b) / math.sqrt(max(1, len(a) * len(b)))
            for a, b in pairwise(terms.values())
        ]
        boosted = adjacent(base_scores, edges)
        if rank is not None:
            base_scores, boosted = rank(original[positions[i]], terms, idf, edges)
        agreed = sorted(k for k in keys if values[k] == "1")
        row = {
            "stage": stage,
            "report": i,
            "cut": view["cut"],
            "available": len(keys),
            "vehicle": view["vehicle"],
            "history": next(iter(agreed), ""),
            "intact": len(visible),
            "chars": cost,
        }
        for m, scores in zip(RULES, (base_scores, boosted, boosted), strict=True):
            pick = choose(scores, keys, values, m == "filtered")
            row[m] = pick
            row[m + "_safe"] = pick if pick in agreed else ""
        ranked = sorted(
            (k for k, v in zip(keys, boosted, strict=True) if v > 0),
            key=lambda k: -boosted[keys.index(k)],
        )
        decisions.append(
            [
                int(row["filtered"][1:] or 0),
                [[int(k[1:]), int(values[k] == "1")] for k in ranked],
            ]
        )
        rows.append(row)
    (out / "links.jsonl").write_text("".join(json.dumps(r) + "\n" for r in decisions))
    save(out / "report-links.csv", rows)
    save(
        out / "report-lock.csv",
        [
            {"file": k, "sha256": sha(out / k)}
            for k in ("history.csv", "relations.json", "report-links.csv")
        ],
    )


def build_peak(notes, base, windows, out):
    folder = out / "assertions"
    folder.mkdir()
    build(notes, base, windows, folder, True)


def score(notes, out):
    verify(
        notes,
        out,
        "report-lock.csv",
        STUDY + ("/assertions" if out.name == "assertions" else ""),
    )
    report_scores(notes, out, "report-links.csv", RULES)


if __name__ == "__main__":
    {"build": build, "peak": build_peak, "score": score}[sys.argv[1]](
        *map(Path, sys.argv[2:])
    )
