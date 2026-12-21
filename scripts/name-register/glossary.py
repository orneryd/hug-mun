"""Names supply addresses only. Keep both discovery and literal occurrence offsets."""

import itertools
import re
from collections import defaultdict

from prepare_parents import STOP

TOKEN = re.compile(r"[^\W_]+(?:[-'][^\W_]+)*", re.UNICODE)
EXCLUDE = STOP | {
    "i",
    "me",
    "us",
    "we",
    "our",
    "they",
    "yours",
    "he",
    "she",
    "his",
    "hers",
    "its",
    "it",
    "them",
    "theirs",
    "my",
    "mine",
    "myself",
    "yourself",
    "itself",
    "himself",
    "herself",
    "themselves",
    "ourselves",
    "him",
    "her",
    "a",
    "an",
    "for",
    "of",
    "to",
    "by",
    "and",
    "or",
    "at",
    "as",
    "was",
    "is",
    "were",
    "on",
    "with",
    "that",
    "be",
    "from",
    "in",
    "not",
    "this",
    "the",
    "so",
    "yes",
    "no",
    "there",
    "then",
    "here",
    "if",
}


def stream(text):
    for m in TOKEN.finditer(text):
        w = m.group()
        end = m.end()
        if w.casefold().endswith("'s") and len(w) > 2:
            w = w[:-2]
            end -= 2
        yield w.casefold(), m.start(), end


def normalize(text):
    tokens = list(stream(text))
    if tokens and tokens[0][0] in ("a", "an", "the"):
        tokens = tokens[1:]
    if not 1 <= len(tokens) <= 6:
        return None
    words = tuple(t[0] for t in tokens)
    if any(not text[a[2] : b[1]].isspace() for a, b in itertools.pairwise(tokens)):
        return None
    if not any(
        w not in EXCLUDE and len(w) >= 2 and any(c.isalpha() for c in w) for w in words
    ):
        return None
    return words


def spans(text, lexicon):
    ts = list(stream(text))
    for i, (token, lo, _) in enumerate(ts):
        if (node := lexicon.get(token)) is None:
            continue
        for j in range(i, min(i + 6, len(ts))):
            if j != i:
                if not text[ts[j - 1][2] : ts[j][1]].isspace():
                    break
                node = node.get(ts[j][0])
                if node is None:
                    break
            if None in node:
                yield (node[None], lo, ts[j][2])


def outer(hits):
    return [
        (k, a, b)
        for k, a, b in hits
        if not any(x <= a and b <= y and (x, y) != (a, b) for _, x, y in hits)
    ]


class Register:
    def __init__(self, records, rows, extra=()):
        self.raw = defaultdict(list)
        self.lex = {}
        self.positions = defaultdict(lambda: defaultdict(list))

        def register(key, pointer):
            if not key:
                return
            name = " ".join(key)
            self.raw[name].append(pointer)
            node = self.lex
            for token in key:
                node = node.setdefault(token, {})
            node[None] = name

        for row in rows:
            src, a, b = row["Source"], row["Lo"], row["Hi"]
            assert records[src][a:b] == row["Surface"]
            register(normalize(row["Surface"]), (src, a, b, row["Label"]))
        for src, text in records.items():
            for token, a, b in stream(text):
                if any(c.isalpha() for c in token) and any(c.isdigit() for c in token):
                    register(normalize(token), (src, a, b, "code"))
        for term in extra:
            register(normalize(term), (None, None, None, "directory"))
        for src, text in records.items():
            for name, a, b in spans(text, self.lex):
                self.positions[name][src].append((a, b))

    def find(self, text):
        return [h for h in spans(text, self.lex) if self.positions.get(h[0])]
