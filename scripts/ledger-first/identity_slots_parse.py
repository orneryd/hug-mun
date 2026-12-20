"""Isolated pinned parser. Takes only masked, deduplicated strings in lexical order."""

import json
import sys
from pathlib import Path


def parse(nlp, texts):
    for doc in nlp.pipe(texts, batch_size=48, n_process=1):
        yield [
            [
                t.i,
                t.head.i,
                t.dep_,
                t.pos_,
                t.lemma_.casefold(),
                t.text.casefold(),
                t.is_stop,
            ]
            for t in doc
        ]


def main(src, dest):
    import spacy

    nlp = spacy.load("en_core_web_sm", exclude=["ner"])
    assert nlp.meta["version"] == "3.8.0" and spacy.__version__ == "3.8.11"
    texts = json.loads(src.read_text())
    assert texts == sorted(set(texts))
    with dest.open("x") as f:
        for i, row in enumerate(parse(nlp, texts), 1):
            f.write(json.dumps(row) + "\n")
            if i % 2000 == 0:
                print(i, flush=True)
    print(len(texts), "masked texts")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
