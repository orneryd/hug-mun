"""Only source reports supply candidate parents. A term is never an entity ID."""

import csv
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

from measure import sha

WORD = re.compile(r"[^\W_]{3,}", re.UNICODE)
STOP = {
    "you",
    "your",
    "she",
    "her",
    "him",
    "they",
    "them",
    "their",
    "this",
    "that",
    "these",
    "those",
    "who",
    "whom",
    "which",
    "what",
    "how",
    "where",
    "why",
    "when",
    "any",
    "some",
    "all",
    "more",
    "both",
    "one",
    "other",
    "something",
    "anything",
    "someone",
    "everyone",
    "each",
    "such",
    "myself",
    "itself",
    "ourselves",
    "have",
    "get",
    "need",
    "want",
    "use",
    "help",
    "give",
    "show",
    "know",
    "can",
    "could",
    "will",
    "would",
    "should",
    "may",
    "make",
    "tell",
    "say",
    "think",
    "suggest",
    "ask",
    "recommend",
    "find",
    "like",
    "provide",
    "share",
    "thank",
    "mention",
    "time",
    "day",
    "week",
    "month",
    "year",
}


def names(text):
    return {t for t in WORD.findall(text.casefold()) if t not in STOP and t.isalpha()}


def prepare(rows, spans):
    index = defaultdict(list)
    for r in rows:
        src = r["id"]
        terms = set()
        for _, _, a, b, verb, actor, obj, _ in spans[src]:
            terms.update(("verb", v, a, b) for v in names(verb))
            for pair in (actor, obj):
                if pair:
                    x, y = pair
                    terms.update(("head", v, x, y) for v in names(r["text"][x:y]))
        unique = {}
        for kind, key, x, y in sorted(terms):
            unique.setdefault(kind + "/" + key, [src, x, y])
        for k, address in unique.items():
            index[k].append(address)
    return {
        k: v for k, v in sorted(index.items()) if 2 <= len(v) <= max(2, len(rows) // 12)
    }


def run(s, notes, out):
    with (notes / "action-rows/inventory.csv").open() as f:
        saved = {r["scope"]: r["graph"] for r in csv.DictReader(f)}
    dest = out / "members"
    dest.mkdir()
    for k, checksum in saved.items():
        file = s / "action-rows-v1/replay/spans" / (k + ".json")
        assert sha(file) == checksum
        spans = json.loads(file.read_text())["spans"]
        raw = json.loads((out / "input" / file.name).read_text())
        rows = prepare(raw["reports"], spans)
        (dest / file.name).write_text(json.dumps(rows, separators=(",", ":")))
        print(k, len(rows), sum(map(len, rows.values())), flush=True)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
