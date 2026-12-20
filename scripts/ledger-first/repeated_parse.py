"""Isolated parser pass. Only one predicate may inherit a sentence-wide date."""

import json
import sys
from pathlib import Path

from role_match_parse import DAYS, parse


def extract(doc):
    _, frames = parse(doc)
    result = []
    for verb, frame in zip((t for t in doc if t.pos_ == "VERB"), frames, strict=True):
        sentence = verb.sent
        sole = sum(t.pos_ == "VERB" for t in sentence) == 1
        places = set()
        for prep in verb.children:
            if prep.dep_ != "prep" or prep.lower_ not in (
                "at",
                "in",
                "near",
                "from",
                "to",
                "outside",
                "inside",
            ):
                continue
            for obj in prep.children:
                if (
                    obj.dep_ == "pobj"
                    and obj.pos_ == "PROPN"
                    and obj.lower_ not in DAYS
                ):
                    places.add(
                        " ".join(t.lower_ for t in obj.subtree if t.pos_ == "PROPN")
                    )
        result.append(
            [frame, next(iter(places)) if len(places) == 1 else "", sole, sentence.text]
        )
    return result


def run(out):
    import spacy

    nlp = spacy.load("en_core_web_sm", exclude=["ner"])
    assert spacy.__version__ == "3.8.7" and nlp.meta["version"] == "3.8.0"
    texts = json.loads((out / "texts.json").read_text())
    with (out / "parsed.jsonl").open("w") as target:
        for i, doc in enumerate(nlp.pipe(texts, batch_size=128), 1):
            print(json.dumps(extract(doc), separators=(",", ":")), file=target)
    assert i == len(texts)
    print(i, "texts parsed")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
