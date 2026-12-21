"""Follow up only on uncovered search terms. Keep offsets and original wording."""

import json
import sys
from collections import defaultdict
from pathlib import Path

from glossary import EXCLUDE, stream
from page import Reader
from prepare_parents import STOP

GENERIC = {
    "thing",
    "things",
    "information",
    "context",
    "fact",
    "facts",
    "detail",
    "details",
    "conversation",
    "conversations",
    "chat",
    "chats",
    "event",
    "events",
    "example",
    "examples",
    "order",
    "sequence",
    "history",
    "summary",
    "timeline",
    "mention",
    "mentioned",
    "summarize",
    "describe",
    "discuss",
    "discussed",
    "chronological",
    "specifically",
    "question",
    "answer",
    "explain",
    "remember",
    "previously",
    "including",
    "include",
}


def forms(text):
    return {w for w, _, _ in stream(text)}


def parts(text, syntax):
    words = {}
    for i, (a, n, lemma, pos, dep, head, _) in enumerate(syntax):
        if pos not in ("VERB", "NOUN", "PROPN", "ADJ", "NUM"):
            continue
        raw = text[a : a + n]
        normalized = raw.casefold()
        if (
            normalized in GENERIC | EXCLUDE | STOP
            or lemma.casefold() in GENERIC | EXCLUDE | STOP
        ):
            continue
        if len(normalized) < 3 and not any(c.isdigit() for c in raw):
            continue
        if not any(c.isalnum() for c in raw):
            continue
        if normalized not in forms(raw):
            continue
        words[i] = (a, a + n, normalized)
    out = []
    visited = set()

    def append(indices):
        parts = [words[i] for i in sorted(indices)]
        key = tuple(x[2] for x in parts)
        if len(key) == len(set(key)) and key not in visited:
            out.append(parts)
            visited.add(key)

    prev = None
    for i in words:
        head = syntax[i][5]
        if head != i and head in words:
            append([i, head])
        if prev is not None and i - prev <= 3:
            append([i, prev])
        append([i])
        prev = i
    return out


def plan(text, syntax, seen, postings):
    candidates = []
    facts = []
    for i, p in enumerate(parts(text, syntax)):
        support = [seen & postings.get(t, set()) for _, _, t in p]
        shared = set.intersection(*support)
        matched = sum(map(bool, support))
        facts.append([p, len(shared), list(map(len, support))])
        if shared:
            continue
        # Prefer pairs where exactly one component is missing, followed by
        # individually visible terms whose requested co-occurrence is missing.
        order = (
            0
            if len(p) == 2 and matched == 1
            else 1
            if matched == 2
            else 2
            if len(p) == 2
            else 3
        )
        candidates.append((order, -sum(map(len, support)), i))
    if not candidates:
        return {"checks": facts, "focus": None, "query": None}
    _, _, i = min(candidates)
    query = " ".join(text[a:b] for a, b, _ in facts[i][0])
    return {"checks": facts, "focus": i, "query": query}


def run(s, graph):
    dest = graph / "queries"
    dest.mkdir()
    syntax = {
        (k, j): ts
        for k, j, ts in json.loads(
            (s / "bound-reader-v1/parsed/requests.json").read_text()
        )
    }
    for file in sorted((graph / "input").glob("*.json")):
        k = file.stem
        r = Reader(s / "chain-reader-v1/final/chains", k)
        raw = json.loads(file.read_text())
        assert [x["id"] for x in raw["reports"]] == r.keys
        postings = defaultdict(set)
        for i, report in enumerate(raw["reports"]):
            for term in forms(report["text"]):
                postings[term].add(i)
        result = []
        for qi, q in enumerate(raw["questions"]):
            text = q["text"]
            ts = syntax.pop((k, qi))
            walk = r.orders["walk"][qi].tolist()
            for cut in (72, 96):
                page = walk[:cut]
                p = plan(text, ts, set(page), postings)
                starts = []
                if p["focus"] is not None:
                    focus = p["checks"][p["focus"]][0]

                    def score(i, focus=focus, postings=postings):
                        return sum(i in postings.get(t, set()) for _, _, t in focus)

                    starts = [
                        r.keys[i] for i in sorted(page, key=lambda x: -score(x))[:4]
                    ]
                result.append(dict(index=qi, cut=cut, base=starts, **p))
        assert len(result) == 40
        (dest / file.name).write_text(json.dumps(result, separators=(",", ":")))
    assert not syntax


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
