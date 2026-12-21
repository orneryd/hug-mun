"""Find proposals from the reports alone. No questions or labels are passed to mine."""

import hashlib
import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from snowballstemmer import stemmer

STEM = stemmer("english")
SUBJ = re.compile(r"\b(i|we)\b", re.IGNORECASE)
NEG = re.compile(
    r"\b(?:never|not|no|nothing|none|neither|without|haven't|hadn't|hasn't|don't|didn't|can't|wasn't|weren't|won't|cannot|isn't|aren't|couldn't)\b",
    re.IGNORECASE,
)
SKIP = {
    "the",
    "for",
    "and",
    "you",
    "are",
    "with",
    "have",
    "was",
    "did",
    "has",
    "that",
    "this",
    "not",
    "never",
    "been",
    "about",
    "any",
    "but",
    "from",
    "all",
    "just",
    "there",
    "like",
    "very",
    "our",
    "can",
    "will",
    "would",
    "think",
    "when",
    "what",
    "which",
    "where",
    "want",
    "need",
    "really",
    "some",
    "something",
    "had",
    "now",
    "know",
    "trying",
    "how",
    "into",
    "them",
    "they",
    "out",
    "before",
    "after",
    "recently",
    "these",
    "those",
    "more",
    "using",
    "previously",
    "worked",
    "first",
    "time",
    "already",
    "actually",
    "could",
    "still",
    "make",
    "used",
    "haven't",
    "can't",
    "don't",
    "didn't",
    "isn't",
    "new",
}


def sentences(reports):
    for r in reports:
        # Preserve offsets and exclude fenced code and quoted lines.
        for match in re.finditer(
            r"(?m)^```[\s\S]*?(?:^```|\Z)|[^\n.!?]+(?:[.!?]+|$|(?=\n))", r["text"]
        ):
            text = match.group().strip()
            if (
                not 12 <= len(text) <= 320
                or text.startswith(("`", ">", '"', "“"))
                or text.endswith("?")
            ):
                continue
            text = text.replace("’", "'")
            actor = SUBJ.search(text)
            if not actor or actor.start() > 55:
                continue
            raw = [
                w
                for w in re.findall(r"[a-z][a-z0-9'-]{2,}", text.lower())
                if w not in SKIP
            ]
            terms = frozenset(STEM.stemWords(raw))
            if terms:
                yield (
                    r["id"],
                    match.start(),
                    text,
                    actor[1].lower(),
                    bool(NEG.search(text)),
                    terms,
                )


def mine(reports):
    rows = list(sentences(reports))
    count = Counter(w for row in rows for w in row[-1])
    weights = {w: math.log((len(rows) + 1) / c) + 1 for w, c in count.items()}
    inverted = defaultdict(list)
    mass = []
    for i, (_, _, _, actor, neg, tokens) in enumerate(rows):
        mass.append(sum(weights[w] for w in sorted(tokens)))
        if not neg:
            for w in tokens:
                inverted[actor, w].append(i)
    balanced = []
    for i, (key, _, _, actor, neg, tokens) in enumerate(rows):
        if not neg:
            continue
        candidates = defaultdict(float)
        for w in sorted(tokens):
            other = inverted[actor, w]
            if len(other) > 300:
                continue
            for j in other:
                if rows[j][0] != key:
                    candidates[j] += weights[w]
        rank = sorted(
            (-2 * score / (mass[i] + mass[j]), i, j) for j, score in candidates.items()
        )
        balanced.extend(rank[:4])
    chosen = {}
    for _, i, j in sorted(balanced):
        a, b = rows[i], rows[j]
        pair = tuple(sorted([a[0], b[0]]))
        if pair not in chosen:
            chosen[pair] = [a[:3], b[:3]]
        if len(chosen) == 40:
            break
    return list(chosen.values())


def main(source, out):
    paths = sorted(source.glob("*.json"))
    assert len(paths) == 100
    seal = hashlib.sha256(
        "".join(hashlib.sha256(p.read_bytes()).hexdigest() for p in paths).encode()
    ).hexdigest()
    assert seal == "2b662f1f6d98bffcf127511d9257806aa0cab8bd46a30c2a17ae915a078a1945"
    pairs = []
    for p in paths:
        data = json.loads(p.read_text())
        hits = mine(data["reports"])
        pairs.extend([data["scope"], a, b] for a, b in hits)
        print(data["scope"], len(hits), flush=True)
    (out / "proposals.json").write_text(json.dumps(pairs))
    ordered = [[a[2], b[2]] for _, a, b in pairs]
    (out / "text.json").write_text(json.dumps(ordered + [[y, x] for x, y in ordered]))


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
