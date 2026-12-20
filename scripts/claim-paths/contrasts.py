"""Contrast choosing a report by retrieval with requiring a unique role match."""

import csv
import json
import sys
from pathlib import Path


def prepare(notes, out):
    import spacy
    from parse_local import parse
    from role_match_parse import parse as roles

    nlp = spacy.load("en_core_web_sm")
    with (notes / "temporal-role-match/contrasts.csv").open() as f:
        texts = sorted(
            {r[k] for r in csv.DictReader(f) for k in ("first", "second", "query")}
        )
    parsed = {d.text: [parse(d), roles(d)[1]] for d in nlp.pipe(texts)}
    (out / "controls.json").write_text(json.dumps(parsed))


def run(notes, out):
    import numpy as np
    from clauses import csv_rows
    from discover import graph, keywords, save
    from linkage import candidates, features, fields
    from reader import load
    from role_match import frame_score
    from witness import vector

    parsed = load(out / "controls.json")
    rows = []
    with graph(out) as execute:
        for r in csv_rows(notes / "temporal-role-match/contrasts.csv"):
            keys = ["first", "second", "query"]
            turns = {k: i for i, k in enumerate(keys, 1)}
            raw = {k: keywords(r[k]) for k in keys}
            vecs = {k: np.asarray(vector(r[k])) for k in keys}
            parts = {k: fields(parsed[r[k]][0]) for k in keys}
            words = {k: features(p) for k, p in parts.items()}
            links, base, *_ = candidates(
                keys,
                turns,
                vecs,
                vecs["query"],
                parts,
                words,
                words["query"],
                3,
                {},
                raw,
            )
            links = [p for p in links if p[0] == "query"]
            base = [p for p in base if p[0] == "query"]
            reports = [
                {"ID": k, "Turn": turns[k], "Vector": vecs[k].tolist(), "Text": r[k]}
                for k in keys
            ]
            result = execute(
                {
                    "Query": r["query"],
                    "Vector": vecs["query"].tolist(),
                    "Reports": reports,
                    "Links": links,
                    "Adjacent": base,
                    "Cut": 3,
                }
            )
            row = {"case": r["case"], "candidates": len(links)}
            for name in ("Joint", "Recent"):
                ranked = result[name]
                row[name] = turns[ranked[1]] if ranked else 0
            choices = [
                turns[b]
                for a, b in links
                if frame_score(
                    parsed[r[a]][1], parsed[r[b]][1], r["scope"] in ("same", b)
                )[3]
            ]
            row["unique"] = choices[0] if len(choices) == 1 else 0
            rows.append(row)
    save(out / "controls.csv", rows)


def score(notes, out, doc):
    from clauses import csv_rows
    from discover import save, sha

    assert sha(doc / "controls.csv") == sha(out / "controls.csv")
    key = {
        r["case"]: int(r["answer"])
        for r in csv_rows(notes / "temporal-role-match/contrast-key.csv")
    }
    rows = csv_rows(out / "controls.csv")
    assert len(rows) == len(key) == 20
    summary = []
    for m in ("Recent", "Joint", "unique"):
        vals = [(int(r[m]), key[r["case"]]) for r in rows]
        summary.append(
            {
                "method": m,
                "right": sum(a == b != 0 for a, b in vals),
                "wrong": sum(a != b and a != 0 for a, b in vals),
                "withheld": sum(a == 0 for a, b in vals),
                "correct_holds": sum(a == b == 0 for a, b in vals),
                "missed": sum(a == 0 and b != 0 for a, b in vals),
            }
        )
    save(out / "control-scores.csv", summary)


if __name__ == "__main__":
    {"prepare": prepare, "run": run, "score": score}[sys.argv[1]](
        *map(Path, sys.argv[2:])
    )
