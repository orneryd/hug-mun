"""Offline parser, isolated from evaluation and the benchmark environment."""

import json
import re
import sys
from pathlib import Path

BLOCK = re.compile(
    r"\b(?:not|unless|never|might|could|if|would|may|will|should|no|either|instead|whether|plan(?:s|ned)?|reportedly|unsure|possibly|cancel\w*)\b|\?|n['’]t\b",
    re.IGNORECASE,
)


def chunks(doc):
    """Coordinates of a noun phrase. A phrase never establishes coreference."""
    for x in doc.noun_chunks:
        root = x.root
        if root.pos_ not in {"PROPN", "NOUN"} or len(x) > 7 or len(x.text) > 60:
            continue
        if root.dep_ not in ("nsubj", "nsubjpass", "pobj", "dobj", "attr", "conj"):
            continue
        if any(t.pos_ in ("PRON", "NUM") or t.ent_type_ in ("DATE", "TIME") for t in x):
            continue
        if "\n" in x.text or BLOCK.search(x.text):
            continue
        yield [x.start_char, x.end_char, root.dep_]


def boundaries(doc):
    cuts = {0, len(doc.text)}
    for sent in doc.sents:
        if sent.start_char and re.search(r"[.?!;]\s*$", doc.text[: sent.start_char]):
            cuts.add(sent.start_char)
        if BLOCK.search(sent.text):
            continue
        for t in sent:
            if t.dep_ != "conj" or t.pos_ != "VERB" or t.head.pos_ != "VERB":
                continue
            if t.head.dep_ != "ROOT" or t.i <= sent.start:
                continue
            left = t.left_edge
            if left.i <= sent.start:
                continue
            prev = doc[left.i - 1]
            if prev.lower_ not in ("then", "and", "but") and prev.text != ";":
                continue
            if t.head.i >= left.i:
                continue
            if any(
                x.dep_ in ("aux", "auxpass", "neg", "mark") for x in t.head.children
            ):
                continue
            cuts.add(left.idx)
    return sorted(cuts)


def run(lab):
    import spacy

    nlp = spacy.load("en_core_web_sm")
    assert spacy.__version__ == "3.8.7" and nlp.meta["version"] == "3.8.0"
    texts = json.loads((lab / "texts.json").read_text())
    rows = [
        (boundaries(doc), list(chunks(doc))) for doc in nlp.pipe(texts, batch_size=64)
    ]
    (lab / "syntax.json").write_text(json.dumps(rows))


if __name__ == "__main__":
    run(Path(sys.argv[1]))
