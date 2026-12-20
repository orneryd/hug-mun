"""Isolated dependency parse of visible evidence. A frame never spans predicates."""

import json
import re
import sys
from pathlib import Path

# Reversible search hints only. Distinguish objects by their modifiers.
FAMILIES = (
    ("bike", "bicycle"),
    ("repair", "fix", "mend"),
    ("purchase", "buy"),
    ("obtain", "get", "receive"),
    ("visit", "see"),
    ("return", "give back"),
    ("begin", "start"),
    ("finish", "complete"),
    ("move", "relocate"),
    ("schedule", "book"),
    ("cancel", "call off"),
    ("install", "fit"),
)
ALIAS = {x: terms[0] for terms in FAMILIES for x in terms}
FUTURE = re.compile(
    r"\b(?:plan(?:s|ned|ning)?|would|might|will|could|if|unless|intend(?:s|ed)?|may|should|scheduled|tomorrow|possibly|perhaps|hope|hoping|want)\b|\?",
    re.IGNORECASE,
)
DENIAL = re.compile(r"\b(?:not|never|no|cancel(?:s|led|ed)?)\b|n['’]t\b", re.IGNORECASE)
DAYS = {"monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"}


def normalize(t):
    return t.lemma_.casefold().strip()


def noun(t):
    if t is None:
        return ""
    w = normalize(t)
    if w in ("i", "me"):
        return "@speaker"
    if t.pos_ not in ("NOUN", "PROPN", "NUM"):
        return ""
    return ALIAS.get(w, w)


def props(t):
    if t is None:
        return []
    return sorted(
        {
            normalize(c)
            for c in t.children
            if c.dep_ in ("amod", "compound", "nummod", "poss") and c.pos_ != "PRON"
        }
    )


def one(tokens):
    return tokens[0] if len(tokens) == 1 else None


def parse(doc):
    words = sorted({normalize(t) for t in doc if t.is_alpha and len(normalize(t)) > 2})
    frames = []
    for v in doc:
        if v.pos_ != "VERB":
            continue
        direct = list(v.children)
        passive = [x for x in direct if x.dep_ == "nsubjpass"]
        if passive or any(x.dep_ == "auxpass" for x in direct):
            agents = [
                x
                for y in direct
                if y.dep_ == "agent"
                for x in y.children
                if x.dep_ == "pobj"
            ]
            actor = one(agents)
            obj = one(passive)
        else:
            actor = one([x for x in direct if x.dep_ == "nsubj"])
            obj = one([x for x in direct if x.dep_ in ("dobj", "obj")])
        action = " ".join(
            [normalize(v)] + [normalize(x) for x in direct if x.dep_ == "prt"]
        )
        sent = v.sent
        risk = bool(FUTURE.search(sent.text) or DENIAL.search(sent.text))
        days = sorted({x.lower_ for x in sent if x.lower_ in DAYS})
        mods = props(obj)
        owner = any(
            c.dep_ == "poss" and c.lower_ in ("my", "our")
            for t in (actor, obj)
            if t is not None
            for c in t.children
        )
        frames.append(
            [noun(actor), ALIAS.get(action, action), noun(obj), mods, days, risk, owner]
        )
    return words, frames


def run(folder):
    import spacy

    model = spacy.load("en_core_web_sm", exclude=["ner"])
    assert spacy.__version__ == "3.8.7" and model.meta["version"] == "3.8.0"
    texts = json.loads((folder / "texts.json").read_text())
    with (folder / "parsed.jsonl").open("w") as f:
        for i, doc in enumerate(model.pipe(texts, batch_size=128), 1):
            f.write(json.dumps(parse(doc), separators=(",", ":")) + "\n")
            if i % 10000 == 0:
                print(i, len(texts), flush=True)
    assert i == len(texts)
    print(i, "parsed")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
