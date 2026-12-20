"""Mask recognized calendar expressions before independent parsing."""

import json
import re
import sys
from pathlib import Path

from clauses import csv_rows
from event_year import AGO, CLOCK
from fields_ingest import STAMP
from measure import sha
from reader import load
from specialist_extract import fictional
from window_pack import questions
from witness_gate import requests

CONTROL = [
    "Mara repaired the bicycle on May 4.",
    "Mara repaired the bicycle on July 9, 2024.",
    "Tara repaired the bicycle on May 4.",
    "Mara sold the bicycle on May 4.",
    "Mara repaired the kettle on May 4.",
    "The bicycle was repaired by Mara on May 4.",
    "She repaired the bicycle on May 4.",
    "Mara did not repair the bicycle on May 4.",
    "Mara asked Tara to repair the bicycle on May 4.",
    "Mara repaired the bicycle and Tara sold the kettle.",
]


def mask(text):
    text = STAMP.sub("DATE", text)
    text = re.sub(r"\b(?:19|20)\d{2}\b", "DATE", text)
    return " ".join(CLOCK.sub("TIME", AGO.sub("TIME", text)).split())


def graphs(notes, prior):
    for r in csv_rows(notes / "temporal-event-spans/graphs.csv"):
        if r["scope"] == "fiction":
            continue
        path = prior / "graph" / (r["scope"] + ".json")
        assert sha(path) == r["sha"]
        yield r["scope"], load(path)[1]


def prepare(s, notes, prior, lab):
    corpus = set()
    for _, bank in graphs(notes, prior):
        for spans in bank.values():
            for _, _, body, _, _, dates in spans:
                if dates:
                    corpus.add(mask(body))
    reports, _ = fictional(notes / "temporal-agreement")
    corpus.update(mask(r["text"]) for r in reports)
    corpus.update(map(mask, CONTROL))
    for ask in questions(s, notes).values():
        corpus.update(map(mask, requests(ask)))
    (lab / "masked.json").write_text(json.dumps(sorted(corpus)))
    print(len(corpus), "strings prepared")


if __name__ == "__main__":
    prepare(*map(Path, sys.argv[1:]))
