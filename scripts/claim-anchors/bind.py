"""Compare independently asserted clauses. No assertion promotes an occurrence."""

import json
import re
import sys
from pathlib import Path

FUTURE = {"could", "would", "might", "may", "will", "should", "shall", "must", "'ll"}
GUARD = re.compile(
    r"\b(if|unless|suppose|maybe|perhaps|probably|apparently|hypothetically)\b",
    re.IGNORECASE,
)
SKIP = {
    "plan",
    "intend",
    "hope",
    "expect",
    "want",
    "think",
    "say",
    "hear",
    "wonder",
    "wish",
    "suppose",
    "believe",
    "imagine",
    "guess",
    "seem",
    "try",
    "prefer",
    "feel",
}


def claims(doc):
    for v in doc:
        # Separate plans and embedded propositions from unqualified assertions.
        if v.pos_ != "VERB" or v.dep_ != "ROOT" or v.lemma_.lower() in SKIP:
            continue
        if GUARD.search(v.sent.text) or "?" in v.sent.text or '"' in v.sent.text:
            continue
        kids = list(v.children)
        actors = [t.lower_ for t in kids if t.dep_ == "nsubj"]
        if actors not in (["i"], ["we"]):
            continue
        if any(t.lower_ in FUTURE for t in kids):
            continue
        neg = any(t.dep_ == "neg" or t.lower_ == "never" for t in kids)
        for obj in kids:
            if obj.dep_ not in ("obj", "dobj") or obj.pos_ not in ("NOUN", "PROPN"):
                continue
            if any(t.dep_ == "conj" for t in obj.children):
                continue
            parts = [
                t
                for t in obj.children
                if t.dep_ in ("poss", "compound", "amod", "nummod")
            ]
            name = " ".join(t.lemma_.lower() for t in [*parts, obj])
            action = " ".join(
                [v.lemma_.lower()] + [t.lower_ for t in kids if t.dep_ == "prt"]
            )
            negative = neg or any(t.lower_ == "no" for t in obj.children)
            yield [actors[0], action, name, negative]


def bind(first, second):
    return sorted(
        {
            tuple(a[:3])
            for a in first
            for b in second
            if a[3] and not b[3] and a[:3] == b[:3]
        }
    )


def parse(out):
    import en_core_web_sm

    parser = en_core_web_sm.load(disable=["ner"])
    phrases = list(
        dict.fromkeys(
            s for pair in json.loads((out / "text.json").read_text()) for s in pair
        )
    )
    frames = {
        p: list(claims(d))
        for p, d in zip(phrases, parser.pipe(phrases, batch_size=64), strict=True)
    }
    (out / "frames.json").write_text(json.dumps(frames))
    print(
        "phrases",
        len(phrases),
        "with independent frames",
        sum(map(bool, frames.values())),
    )


def merge(prior, out):
    from collections import defaultdict

    pairs = json.loads((out / "proposals.json").read_text())
    votes = json.loads((out / "votes.json").read_text())
    frames = json.loads((out / "frames.json").read_text())
    links = defaultdict(list)
    extra = defaultdict(lambda: defaultdict(dict))
    assert len(votes) == 2 * len(pairs)
    for i, (scope, a, b) in enumerate(pairs):
        keys = bind(frames[a[2]], frames[b[2]])
        nli = votes[i] == votes[i + len(pairs)] == 0
        for tag, keep in [
            ("candidate", True),
            ("exact", keys),
            ("nli", nli),
            ("hold", keys and nli),
        ]:
            if keep:
                links[scope].append([a[0], b[0], tag])
        if keys and nli:
            for actor, action, obj in keys:
                key = json.dumps([actor, action, obj])
                for x, polarity in [(a, "denied"), (b, "asserted")]:
                    extra[scope][x[0]].setdefault(key, set()).add(polarity)
    (out / "input").mkdir()
    with (out / "links.jsonl").open("x") as dst:
        for p in sorted(prior.glob("*.json")):
            data = json.loads(p.read_text())
            scope = data["scope"]
            for r in data["reports"]:
                for key, values in extra[scope][r["id"]].items():
                    if len(values) == 1:
                        r["fields"].append({"key": key, "value": next(iter(values))})
            (out / "input" / p.name).write_text(json.dumps(data))
            print(json.dumps({"scope": scope, "links": links[scope]}), file=dst)


if __name__ == "__main__":
    if sys.argv[1] == "parse":
        parse(Path(sys.argv[2]))
    else:
        merge(*map(Path, sys.argv[2:]))
