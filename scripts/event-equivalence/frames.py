"""Extract one provisional frame per clause head, retaining unbound fields."""

import json
import re
import sys
from pathlib import Path

PENDING = {"plan", "intend", "hope", "expect", "schedule", "want", "aim", "propose"}
TIME = re.compile(
    r"\b(?:19\d{2}|20\d{2}|(?:mon|tues|wednes|thurs|fri|satur|sun)day|(?:0?\d|1\d|2[0-3]):[0-5]\d)\b",
    re.IGNORECASE,
)


def names(tokens):
    return sorted({t.lemma_.lower() for t in tokens if t.pos_ in {"PROPN", "NOUN"}})


def frame(v):
    kids = list(v.children)
    actors = [t for t in kids if t.dep_ in {"nsubj", "csubj"}]
    objects = [t for t in kids if t.dep_ in {"dobj", "obj", "nsubjpass", "attr"}]
    for agent in kids:
        if agent.dep_ == "agent":
            actors.extend(t for t in agent.children if t.dep_ == "pobj")
    return {
        "action": v.lemma_.lower(),
        "actor": names(actors),
        "object": names(objects),
        "negative": any(c.dep_ == "neg" for c in kids),
        "pending": any(
            c.dep_ == "aux"
            and c.lower_ in {"will", "may", "might", "would", "could", "should"}
            for c in kids
        )
        or (v.dep_ == "xcomp" and v.head.lemma_.lower() in PENDING),
        "at": v.idx,
    }


def extract(doc):
    return {
        "times": sorted({x.lower() for x in TIME.findall(doc.text)}),
        "events": [frame(t) for t in doc if t.pos_ == "VERB"],
    }


def run(folder):
    import en_core_web_sm

    nlp = en_core_web_sm.load(disable=["ner"])
    pairs = json.loads((folder / "text.json").read_text())
    unique = list(dict.fromkeys(t for p in pairs for t in p))
    parsed = [extract(d) for d in nlp.pipe(unique, batch_size=64)]
    assert len(parsed) == len(unique)
    (folder / "frames.json").write_text(json.dumps(parsed))
    print(len(unique), sum(bool(f["events"]) for f in parsed))


if __name__ == "__main__":
    run(Path(sys.argv[1]))
