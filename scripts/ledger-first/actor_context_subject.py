"""Locate direct active 'you' subjects only in generated answers."""

import json
import re
import sys
from pathlib import Path

from role_match_parse import parse


def perspective(doc):
    frames = parse(doc)[1]
    for verb, f in zip((t for t in doc if t.pos_ == "VERB"), frames, strict=True):
        subjects = [t for t in verb.children if t.dep_ == "nsubj"]
        if (
            f[0]
            or len(subjects) != 1
            or subjects[0].lower_ != "you"
            or any(t.dep_ in ("nsubjpass", "auxpass") for t in verb.children)
            or any(t.dep_ == "conj" for t in subjects[0].children)
            or re.search(r"""["“”‘’]|(?:^|\s)'""", doc.text)
        ):
            continue
        f[0] = "@speaker"
    return frames


def run(axes, out):
    import spacy

    model = spacy.load("en_core_web_sm", exclude=["ner"])
    assert spacy.__version__ == "3.8.7" and model.meta["version"] == "3.8.0"
    drafts = json.loads((axes / "cases.json").read_text())
    texts = sorted({line for r in drafts.values() for line in r["lines"]})
    records = {
        t: perspective(doc) for t, doc in zip(texts, model.pipe(texts), strict=True)
    }
    (out / "perspective.json").write_text(json.dumps(records, separators=(",", ":")))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
