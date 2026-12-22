"""Query-side analysis. Keep the raw question and extracted words private."""

import json
import sys
from pathlib import Path

import spacy

LABELS = {
    "PERSON": "person",
    "GPE": "place",
    "LOC": "place",
    "FAC": "place",
    "DATE": "date",
    "TIME": "date",
}
KIN = {
    "mother",
    "mom",
    "father",
    "dad",
    "daughter",
    "son",
    "sister",
    "brother",
    "parent",
    "aunt",
    "uncle",
    "husband",
    "wife",
    "friend",
    "cousin",
}


def parse(doc):
    found = {}
    for token in doc:
        w = token.text.casefold()
        lemma = token.lemma_.casefold()
        kind = LABELS.get(token.ent_type_)
        if token.pos_ in ("PRON", "DET", "AUX", "ADP", "PUNCT") or not any(
            c.isalnum() for c in w
        ):
            continue
        if kind is None:
            if token.is_stop or token.pos_ not in ("NOUN", "PROPN"):
                continue
            kind = "person" if lemma in KIN else "object"
        if (
            kind == "date"
            and not any(c.isdigit() for c in w)
            and token.is_stop
            and w != "may"
        ):
            continue
        if kind == "date" and w.isdigit() and len(w) < 4:
            continue
        if len(w) < 2:
            continue
        for word in (w, lemma) if kind == "object" else (w,):
            if len(word) > 1:
                found.setdefault(word, set()).add(kind)
    # A surface form cannot earn two votes in a single question.
    return {w: next(iter(k)) for w, k in sorted(found.items()) if len(k) == 1}


def run(path, out):
    nlp = spacy.load("en_core_web_sm")
    data = json.loads(path.read_text())
    rows = [
        v[0] for s, qs in data.items() for v in (qs.values() if s == "fiction" else qs)
    ]
    assert len(rows) >= 2018
    unique = dict.fromkeys(rows)
    result = {
        t: parse(d)
        for t, d in zip(unique, nlp.pipe(unique, batch_size=64), strict=True)
    }
    print(
        "Questions and reports",
        len(rows),
        len(result),
        spacy.__version__,
        nlp.meta["version"],
    )
    out.write_text(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
