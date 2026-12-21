"""Freeze quantities and their grammatical neighborhood before reading questions."""

import csv
import hashlib
import json
import sys
from pathlib import Path

import en_core_web_sm
import spacy


def load(path, digest):
    raw = path.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == digest
    return json.loads(raw)


def heads(doc, lo, hi):
    phrase = doc.char_span(lo, hi, alignment_mode="expand")
    assert phrase is not None
    root = phrase.root
    words = []
    for t in [root, *root.ancestors]:
        if t.pos_ in ("PROPN", "VERB", "NOUN", "ADJ"):
            words.append(t)
        words.extend(
            c
            for c in t.children
            if c.dep_ in {"nsubj", "nsubjpass", "dobj", "compound", "attr"}
            and c.pos_ in {"PROPN", "NOUN", "ADJ"}
        )
        if t.pos_ == "VERB":
            break
    return sorted(
        {(t.idx, t.idx + len(t)) for t in words if t.idx + len(t) <= lo or t.idx >= hi}
    )


def extract(s, notes, out):
    nlp = en_core_web_sm.load(disable=["ner"])
    assert nlp.meta["version"] == "3.7.1" and spacy.__version__ == "3.7.5"
    with (notes / "measure-paths/inventory.csv").open() as f:
        hashes = {Path(r["file"]).stem: r["sha256"] for r in csv.DictReader(f)}
    with (notes / "temporal-event-spans/graphs.csv").open() as f:
        graphs = {r["scope"]: r["sha"] for r in csv.DictReader(f)}
    assert len(graphs) == 101 and graphs.keys() == hashes.keys()
    out.mkdir()
    for k in sorted(graphs):
        rows = load(s / "event-spans-v1/graph" / (k + ".json"), graphs[k])[1]
        old = load(s / "measure-paths-v1/observations" / (k + ".json"), hashes[k])
        data = []
        for key, group in rows.items():
            src = "u" + key
            for record, items in zip(group, old[src], strict=True):
                if items or k == "fiction":
                    data.append((src, record, items))
        fields = []
        phrases = []
        for (src, (base, end, text, _, qualified, _), items), doc in zip(
            data, nlp.pipe([t[1][2] for t in data], batch_size=64), strict=True
        ):
            assert text == doc.text and end - base == len(text)
            for lo, hi, unit, value, local in items:
                h = [[x + base, y + base] for x, y in heads(doc, lo, hi)]
                fields.append(
                    [
                        src,
                        lo + base,
                        hi + base,
                        unit,
                        value,
                        local,
                        qualified,
                        h,
                        base,
                        end,
                        text[lo:hi],
                    ]
                )
            if k == "fiction":
                for chunk in doc.noun_chunks:
                    phrases.append(
                        [
                            src,
                            chunk.start_char + base,
                            chunk.end_char + base,
                            chunk.text,
                        ]
                    )
        (out / (k + ".json")).write_text(json.dumps(fields, separators=(",", ":")))
        if k == "fiction":
            (out / "phrases.json").write_text(json.dumps(phrases))
        print(k, len(fields), flush=True)


if __name__ == "__main__":
    extract(*map(Path, sys.argv[1:]))
