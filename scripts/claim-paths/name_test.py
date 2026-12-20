"""Name substitution in synthetic examples only. Never a transformation of user text."""

import json
import sys
from pathlib import Path


def prepare(out):
    import spacy
    from role_match_parse import parse

    texts = sorted(json.loads((out / "controls.json").read_text()))
    nlp = spacy.load("en_core_web_sm")
    variants = {}
    for name in ("June", "Elena", "James"):
        docs = nlp.pipe([text.replace("June", name) for text in texts])
        variants[name] = {k: parse(d)[1] for k, d in zip(texts, docs, strict=True)}
    (out / "variants.json").write_text(json.dumps(variants))


def run(out, notes):
    from clauses import csv_rows
    from measure import save
    from role_match import frame_score

    variants = json.loads((out / "variants.json").read_text())
    cases = csv_rows(notes / "temporal-role-match/contrasts.csv")
    predictions = []
    for case in cases:
        row = {"case": case["case"]}
        for v, p in variants.items():
            ids = [
                j
                for j, k in enumerate(("first", "second"), 1)
                if frame_score(
                    p[case["query"]], p[case[k]], case["scope"] in (k, "same")
                )[3]
            ]
            row[v] = ids[0] if len(ids) == 1 else 0
        predictions.append(row)
    save(out / "names.csv", predictions)


def score(out, notes, doc):
    from clauses import csv_rows
    from measure import save, sha

    assert sha(doc / "names.csv") == sha(out / "names.csv")
    truth = {
        r["case"]: int(r["answer"])
        for r in csv_rows(notes / "temporal-role-match/contrast-key.csv")
    }
    rows = csv_rows(out / "names.csv")
    summary = []
    for name in ("June", "Elena", "James"):
        v = [(int(r[name]), truth[r["case"]]) for r in rows]
        summary.append(
            {
                "name": name,
                "right": sum(a == b != 0 for a, b in v),
                "wrong": sum(a != b and a != 0 for a, b in v),
                "holds": sum(a == 0 for a, b in v),
                "missed": sum(a == 0 and b != 0 for a, b in v),
            }
        )
    save(out / "name-scores.csv", summary)


if __name__ == "__main__":
    {"prepare": prepare, "run": run, "score": score}[sys.argv[1]](
        *map(Path, sys.argv[2:])
    )
