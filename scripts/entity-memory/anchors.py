"""Provisional, versioned search keys. Never an identity assertion."""

import json
import re
import sys
from collections import Counter
from pathlib import Path

from identity import ALIASES, SKIP

from phrases import contexts

REVISE = re.compile(
    r"\b(?:actually|correction|correct that|i meant|mistaken|another|other|second|different|instead|previously|formerly|no longer)\b",
    re.IGNORECASE,
)
TOKEN = re.compile(
    r"\b(?:[A-Za-z]+\d+[\w-]*|[A-Z][a-z]+[A-Z]\w*|[A-Z]{2,}[A-Z0-9_-]*|[A-Z][a-z]+(?: [A-Z][a-z]+)+)\b"
)
PRONOUN = re.compile(
    r"\b(?:she|he|they|it|her|him|them|its|this|that)\b", re.IGNORECASE
)
BLOCK = {
    "our",
    "my",
    "he",
    "she",
    "i",
    "we",
    "you",
    "it",
    "his",
    "their",
    "her",
    "they",
    "myself",
    "any",
    "mine",
    "your",
    "us",
    "this",
    "next",
    "here",
    "someone",
    "first",
    "last",
    "previous",
    "but",
    "when",
    "how",
    "where",
    "there",
    "good",
    "great",
    "the",
    "that",
    "new",
    "two",
    "thanks",
    "hello",
    "hi",
    "dear",
    "am",
    "pm",
    "ok",
    "yes",
    "no",
    "please",
    "can",
    "would",
    "could",
    "thank",
    "for",
    "as",
    "do",
    "what",
    "why",
    "an",
    "all",
    "let",
    "is",
    "was",
    "who",
    "i'm",
}


def extract(text, phrases):
    owned = set()
    for context in contexts(text):
        parts = phrases[context]
        if len(parts) < 2 or parts[-1] in SKIP | BLOCK:
            continue
        owner, *body = parts
        body[-1] = ALIASES.get(body[-1], body[-1])
        owned.add("owner/" + owner + "/" + " ".join(body))
    labels = set()
    for item in TOKEN.findall(text):
        if not (set(item.casefold().split()) & BLOCK):
            labels.add("token/" + item)
    # Keep the owner whenever present, never join two owners on a shared token.
    return sorted(owned or labels)


def stream(rows, phrases):
    generation = Counter()
    prev = {}
    counts = Counter()
    records = []
    for row in rows:
        text = row["text"]
        names = extract(text, phrases)
        reset = bool(REVISE.search(text))
        if reset:
            generation.update(names)
        keys = [] if reset else [(name, generation[name]) for name in names]
        counts["records"] += 1
        counts[
            "reset"
            if reset
            else "unbound"
            if not keys
            else "single"
            if len(keys) == 1
            else "multiple"
        ] += 1
        strict = keys[0] if len(keys) == 1 else None
        loose = strict
        if not names and not reset and records and PRONOUN.search(text):
            loose = records[-1]["strict"]
            counts["inherited"] += int(loose is not None)
        parents = sorted({prev[k] for k in keys if k in prev}, reverse=True)
        counts["links"] += len(parents)
        for k in keys:
            prev[k] = len(records)
        records.append(
            {"id": row["id"], "strict": strict, "loose": loose, "parents": parents}
        )
    return records, counts


def prepare(source, dst):
    phrases = json.loads((dst / "phrases.json").read_text())
    total = Counter()
    with (dst / "mentions.jsonl").open("x") as fp:
        for path in sorted((source / "input").glob("*.json")):
            data = json.loads(path.read_text())
            rows, c = stream(data["reports"], phrases)
            total.update(c)
            print(json.dumps({"scope": data["scope"], "rows": rows}), file=fp)
    assert total["records"] == 163559
    print(total, flush=True)


if __name__ == "__main__":
    prepare(*map(Path, sys.argv[1:]))
