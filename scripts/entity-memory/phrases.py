"""Collect short local mentions from user messages only, without question access."""

import json
import re
import sys
from pathlib import Path

POSSESSIVE = re.compile(
    r"(?<![\w’'])([Mm]y|[Oo]ur|[A-Z][a-z]+['’]s)\s+([\w-]+(?:[ \t]+[\w-]+){0,5})\b"
)


def contexts(text):
    for m in POSSESSIVE.finditer(text):
        if m[1].lower().replace("’", "'") not in {
            "it's",
            "that's",
            "there's",
            "what's",
            "he's",
            "she's",
            "here's",
            "who's",
            "let's",
        }:
            yield m[0].replace("’", "'")


def collect(src, dst):
    import en_core_web_sm

    nlp = en_core_web_sm.load(disable=["ner", "parser"])
    keys = sorted(
        {
            q
            for p in src.glob("*.json")
            for r in json.loads(p.read_text())["reports"]
            for q in contexts(r["text"])
        }
    )
    out = {}
    for i, (k, d) in enumerate(zip(keys, nlp.pipe(keys, batch_size=256), strict=True)):
        if i % 20000 == 0:
            print(i, len(keys), flush=True)
        owner = d[0].lower_
        start = 1 if owner in {"my", "our"} else 2
        part = []
        noun = 0
        for t in d[start:]:
            if t.pos_ not in {"NOUN", "ADJ", "NUM", "PROPN"}:
                break
            part.append(t.lemma_.casefold())
            if t.pos_ in {"NOUN", "PROPN"}:
                noun = len(part)
        out[k] = [owner, *part[:noun]] if noun else []
    dst.write_text(json.dumps(out, sort_keys=True))


if __name__ == "__main__":
    collect(*map(Path, sys.argv[1:]))
