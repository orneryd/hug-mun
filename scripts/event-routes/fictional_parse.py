"""Parse one fictional source at a time, before constructing any cutoff view."""

import csv
import json
import sys
from pathlib import Path

import en_core_web_sm
import spacy
from extract import frames


def parse(source, out):
    nlp = en_core_web_sm.load()
    assert spacy.__version__ == "3.7.5" and nlp.meta["version"] == "3.7.1"
    rows = {}
    with source.open() as f:
        for r in csv.DictReader(f):
            doc = nlp(r["text"])
            rows[r["id"]] = {
                "actions": list(frames(doc)),
                "names": [
                    {
                        "Label": x.label_,
                        "Surface": x.text,
                        "Lo": x.start_char,
                        "Hi": x.end_char,
                    }
                    for x in doc.ents
                ],
            }
    out.write_text(json.dumps(rows, sort_keys=True))


if __name__ == "__main__":
    parse(*map(Path, sys.argv[1:]))
