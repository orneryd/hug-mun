"""Diagnostic only. Counterfactual parses do not modify the report or populate identity fields."""

import csv
import sys
from pathlib import Path

import spacy


def hints(nlp, text, word):
    original = nlp(text)
    (token,) = [t for t in original if t.text == word]
    likely = (
        "time"
        if token.ent_type_ == "DATE"
        else "person"
        if token.ent_type_ == "PERSON"
        else "uncertain"
    )
    if token.i and original[token.i - 1].lower_ == "by":
        return likely, "uncertain"
    # Numerical dates, ranges and temporal prepositions provide separate calendar evidence.
    before = original[token.i - 1].lower_ if token.i else ""
    after = original[token.i + 1] if token.i + 1 < len(original) else None
    if before in {
        "in",
        "during",
        "last",
        "next",
        "this",
        "since",
        "until",
        "from",
        "through",
        "before",
        "after",
    } or (after is not None and after.like_num):
        return likely, "time"
    roles = []
    for name in ("Elena", "James"):
        rewritten = nlp(text[: token.idx] + name + text[token.idx + len(word) :])
        (trial,) = [t for t in rewritten if t.idx == token.idx]
        roles.append(trial.dep_)
    if roles[0] == roles[1] and roles[0] in {
        "nsubj",
        "dobj",
        "dative",
        "poss",
        "vocative",
    }:
        return likely, "person"
    return likely, "uncertain"


if __name__ == "__main__":
    doc, out = map(Path, sys.argv[1:])
    nlp = spacy.load("en_core_web_sm")
    with (
        (doc / "calendar.csv").open() as f,
        (out / "calendar-check.csv").open("w") as w,
    ):
        writer = csv.writer(w, lineterminator="\n")
        writer.writerow(["case", "expected", "entity_tag", "hint"])
        for r in csv.DictReader(f):
            writer.writerow([r["case"], r["expected"], *hints(nlp, r["text"], "June")])
