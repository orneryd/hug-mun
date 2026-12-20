"""Keep token offsets and dependency heads. No sentence crosses a report."""

import json
import sys
from pathlib import Path

import spacy


def parse(doc):
    return [
        [
            [
                t.idx,
                len(t),
                t.lemma_.lower(),
                t.pos_,
                t.dep_,
                t.head.i - s.start,
                t.ent_type_,
            ]
            for t in s
        ]
        for s in doc.sents
    ]


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    nlp = spacy.load("en_core_web_sm")
    print(spacy.__version__, nlp.meta["version"], flush=True)
    assert nlp.meta["version"] == "3.8.0"
    with (
        (folder / "texts.jsonl").open() as f,
        (folder / "parsed.jsonl").open("x") as dest,
    ):
        pairs = ((t, (scope, k)) for scope, k, t in map(json.loads, f))
        for i, (doc, (scope, k)) in enumerate(
            nlp.pipe(pairs, as_tuples=True, batch_size=64), 1
        ):
            print(json.dumps([scope, k, parse(doc)], separators=(",", ":")), file=dest)
            if i % 1000 == 0:
                print(i, flush=True)
        print(i, flush=True)
