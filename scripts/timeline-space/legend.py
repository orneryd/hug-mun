"""Charge every character of a per-packet phrase key. Never consult the source at decode."""

import re
import string
from collections import Counter, defaultdict
from functools import lru_cache

import tiktoken
from reading import HEADER, print_page
from repeat import PREFIX, decode, encode, unpack
from source_inventory import arrangement

TITLE = "Expand each § code below exactly.\n"
BASE = HEADER["lines"]
VOCAB = tiktoken.get_encoding("o200k_base")
TOKENS = re.compile(r"\S+")
CODE = re.compile("§[A-Z]")


def cost(text):
    return len(VOCAB.encode_ordinary(text))


def raw(bank, page):
    if page["mode"] == "repeat":
        return encode(bank, page["rows"], set(page["new"]))[0]
    assert page["mode"] == "lines"
    return print_page(bank, page["rows"], "lines", 32000)[0]


def key_for(text):
    if "§" in text:
        return []
    header = PREFIX if text.startswith(PREFIX) else BASE
    assert text.startswith(header)
    counts = Counter()
    for line in text[len(header) :].splitlines():
        spans = [m.span() for m in TOKENS.finditer(line)]
        for width in (4, 7, 11):
            for i in range(len(spans) - width + 1):
                start, end = spans[i][0], spans[i + width - 1][1]
                if 16 <= end - start <= 124:
                    counts[line[start:end]] += 1
    choices = sorted(
        ((n - 1) * (len(t) - 2) - 6, t) for t, n in counts.items() if n >= 3
    )
    chosen = []
    # Greedy non-overlap. Decoder never expands a code inside another definition.
    body = text[len(header) :]
    for _, phrase in reversed(choices[-130:]):
        if body.count(phrase) < 3:
            continue
        if cost(phrase) < 5:
            continue
        body = body.replace(phrase, "§" + string.ascii_uppercase[len(chosen)])
        chosen.append(phrase)
        if len(chosen) == 26:
            break
    return chosen


@lru_cache(maxsize=48)
def mapping(words):
    return {"§" + string.ascii_uppercase[i]: w for i, w in enumerate(words)}


def render(text, words):
    if not words:
        return text
    assert "§" not in text and len(words) <= 26
    legend = mapping(tuple(words))
    head, body = text.split("\n", 1)
    for symbol, word in legend.items():
        body = body.replace(word, symbol)
    return TITLE + "".join(f"{a}={b}\n" for a, b in legend.items()) + head + "\n" + body


def expand(text):
    if not text.startswith(TITLE):
        return text
    d = {}
    rem = text[len(TITLE) :]
    while rem.startswith("§"):
        line, rem = rem.split("\n", 1)
        symbol, word = line.split("=", 1)
        if not CODE.fullmatch(symbol) or symbol in d or "§" in word or not word:
            raise ValueError("ambiguous definition")
        d[symbol] = word
    if not d or not rem.startswith((PREFIX, BASE)):
        raise ValueError("missing legend or instructions")
    return CODE.sub(lambda m: d[m[0]], rem)


def display(bank, rows, words):
    text = encode(bank, rows, set())[0]
    packed = render(text, words)
    assert expand(packed) == text
    return packed


def inspect(bank, page):
    if isinstance(page, list) or page["mode"] != "legend":
        return unpack(bank, page)
    body = display(bank, page["rows"], page["words"])
    assert len(body) <= 32000
    addresses = []
    view = defaultdict(list)
    for (k, j, l, r), part in zip(page["rows"], decode(expand(body)), strict=True):
        start, end, src, *_ = bank[k][j]
        assert src[l:r] == part and 0 <= l < r <= end - start
        addresses.append([int(k[1:]), start + l, start + r])
        view[k].append((start + l, start + r, part))
    return len(body), addresses, dict(view)


def prepare(bank, old):
    literal = raw(bank, old)
    ceiling = cost(literal)
    source = encode(bank, old["rows"], set())[0]
    words = key_for(source)
    compact = render(source, words)
    return ceiling, words, compact, ceiling - cost(compact), len(literal)


def append(bank, old, prep, options):
    ceiling, words, compact, savings, initial = prep
    original = old["rows"]
    base = {
        "added": 0,
        "symbols": 0,
        "tokens": ceiling,
        "room": savings,
        "chars": initial,
    }
    if not words or savings <= 0 or len(compact) >= 32000:
        return old, base
    room = savings
    left = 32000 - len(compact)
    more = []
    for k, j in options:
        text = bank[k][j][2]
        if "§" in text or len(text) + 1 > left:
            continue
        need = cost(text + "\n")
        if need > room:
            continue
        more.append([k, j, 0, len(text)])
        left -= len(text) + 1
        room -= need
        if room < 2:
            break
    while more:
        rows = arrangement(original + more)
        body = display(bank, rows, words)
        tokens = cost(body)
        if tokens <= ceiling and len(body) <= 32000:
            assert set(map(tuple, original)) <= set(map(tuple, rows))
            return {"mode": "legend", "rows": rows, "words": words}, {
                "added": len(more),
                "symbols": len(words),
                "tokens": tokens,
                "room": savings,
                "chars": len(body),
            }
        more.pop()
    return old, base
