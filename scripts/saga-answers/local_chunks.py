"""Independent lexical index over full text. Dense rank remains exchange-level."""

import sqlite3
from collections import Counter

from handoff import resolve


def build(f, directory, split):
    db = sqlite3.connect(":memory:")
    db.execute(
        "create virtual table parts using fts5(body, tokenize='porter unicode61')"
    )
    locations = [None]

    def rows():
        for key in directory:
            text = resolve(f, directory, key)["original"]
            for j, (a, b) in enumerate(split(text)):
                locations.append((key, j))
                yield (text[a:b],)

    db.executemany("insert into parts(body) values (?)", rows())
    db.commit()
    return db, locations


def fuse(index, terms, parents, dense):
    db, locations = index
    matches = {}
    lex = {}
    # The tokenizer only supplies word characters. Quote them even so.
    if terms:
        expression = " OR ".join('"' + t + '"' for t in sorted(terms))
        for (rowid,) in db.execute(
            "select rowid from parts where parts match ? order by rank,rowid limit 192",
            (expression,),
        ):
            k, j = locations[rowid]
            matches.setdefault(k, j)
            lex.setdefault(parents.get(k, k), None)
    scores = Counter()
    for channel in (dense, list(lex)[:24]):
        for i, key in enumerate(channel, 1):
            scores[key] += 1 / (60 + i)
    return sorted(scores, key=lambda k: -scores[k])[:24], matches
