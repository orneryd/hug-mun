"""Freeze source syntax separately from request syntax, with exact offsets."""

import json
import sys
from pathlib import Path

import en_core_web_sm
import spacy


def syntax(nlp, items):
    texts = [x[-1] for x in items]
    for item, doc in zip(items, nlp.pipe(texts, batch_size=64), strict=True):
        assert doc.text == item[-1]
        yield [
            *item[:-1],
            [[w.idx, len(w), w.lemma_, w.pos_, w.dep_, w.head.i, w.tag_] for w in doc],
        ]


def run(s, out):
    nlp = en_core_web_sm.load(disable=["ner"])
    assert spacy.__version__ == "3.7.5" and nlp.meta["version"] == "3.7.1"
    out.mkdir()
    source = s / "field-observations-v1/final"
    files = sorted((source / "input").glob("*.json"))
    assert len(files) == 100
    with (source / "fields.jsonl").open() as data:
        for graph, file in zip(map(json.loads, data), files, strict=True):
            assert graph["scope"] == file.stem
            raw = json.loads(file.read_text())
            texts = {r["id"]: r["text"] for r in raw["reports"]}
            keys = list(dict.fromkeys((r[0], r[8], r[9]) for r in graph["values"]))
            work = [(src, a, b, texts[src][a:b]) for src, a, b in keys]
            blocks = list(syntax(nlp, work))
            (out / file.name).write_text(json.dumps(blocks, separators=(",", ":")))
            print(file.stem, len(blocks), flush=True)
    queries = [
        (f.stem, j, q["text"])
        for f in files
        for j, q in enumerate(json.loads(f.read_text())["questions"])
    ]
    assert len(queries) == 2000
    (out / "requests.json").write_text(
        json.dumps(list(syntax(nlp, queries)), separators=(",", ":"))
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
