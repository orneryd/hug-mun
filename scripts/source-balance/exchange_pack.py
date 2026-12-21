"""Blind paired-source packets. Spend the same maximum input on different widths."""

import json
import sys
from collections import Counter
from functools import cache
from pathlib import Path

from dialogue_pack import clean, stream
from identity_slots_dates import verify
from independent_search import terms
from legend import cost
from measure import save, sha
from reader import load
from reply_search import adjacent, focus

HEADER = "U and A identify user and assistant excerpts by message position. An excerpt may be incomplete. An assistant suggestion is not evidence the user acted.\n"
# List, user width, reply width, number of top pairs to expand.
ARMS = {
    "prior_pool": ("old", 144, 164, 0),
    "hybrid": ("hybrid", 144, 164, 0),
    "flat": ("flat", 144, 164, 0),
    "guided": ("guided", 144, 164, 0),
    "expand": ("guided", 144, 164, 16),
    "long": ("guided", 360, 480, 0),
    "user": ("guided", 260, 96, 0),
}


def around(text, anchor, size):
    width = min(size, len(text))
    start = max(0, min((anchor[0] + anchor[1] - width) // 2, len(text) - width))
    return start, start + width


def span(text, query, back, width):
    start = focus(text, query, back, width)
    return (start, min(start + width, len(text)))


def render(docs, slot):
    k, start, stop, a, b = slot
    t, _, user, reply = docs[k]
    assert (
        k == "u" + str(t)
        and 0 <= start < stop <= len(user)
        and 0 <= a < b <= len(reply)
    )
    return f"U{t} {clean(user[start:stop])}\nA{t + 1} {clean(reply[a:b])}\n"


def unpack(docs, slots, cap):
    view = {}
    body = HEADER
    for slot in sorted(slots, key=lambda row: int(row[0][1:])):
        k, i, j, a, b = slot
        t, _, user, reply = docs[k]
        assert k not in view
        line = render(docs, slot)
        for x, y in zip(line.split("\n")[:-1], (user[i:j], reply[a:b]), strict=True):
            assert x.split(" ", 1)[1].replace("␍", "\r").replace("␊", "\n") == y
        body += line
        view[k] = [(i, j, user[i:j])]
        view["a" + str(t + 1)] = [(a, b, reply[a:b])]
    bill = cost(body)
    assert len(body) <= 32000 and bill <= cap and len(view) == 2 * len(slots)
    return view, len(body), bill


def plan(docs, q, rank, cap, pairs):
    want = set(terms(q))

    @cache
    def anchor(k):
        t, _, u, r = docs[k]
        assert (t, t + 1) in pairs
        i, j = span(u, want, set(), 144)
        return (i, j), span(r, want, set(terms(u[i:j])), 164)

    @cache
    def quote(k, x, y):
        u, r = anchor(k)
        row = [k, *around(docs[k][2], u, x), *around(docs[k][3], r, y)]
        line = render(docs, row)
        return row, len(line), cost(line)

    packets = {}
    for method, (which, x, y, boost) in ARMS.items():
        slots = []
        chars, tokens = len(HEADER), cost(HEADER)
        for i, k in enumerate(rank[which]):
            row, c, n = quote(k, 360 if i < boost else x, 480 if i < boost else y)
            if chars + c > 32000 or tokens + n > cap:
                break
            slots.append(row)
            chars += c
            tokens += n
        assert slots
        unpack(docs, slots, cap)
        packets[method] = slots
    return packets


def run(s, notes, trace, dialogue, out):
    verify(notes, out, "routes-seal.csv", "source-balance")
    directory = out / "pack"
    directory.mkdir()
    seals = []
    counts = Counter()
    for scope, turns, _, _, docs, records in stream(s, notes, trace, dialogue):
        f = scope + ".json"
        ranks = load(out / "wide" / f)
        pairs = adjacent(turns, len(turns))
        layouts = {}
        for name, q, _, _, cap in records:
            if name in ranks:
                layouts[name] = plan(docs, q, ranks[name], cap, pairs)
                counts.update({m: len(rows) for m, rows in layouts[name].items()})
        assert ranks.keys() == layouts.keys()
        dst = directory / f
        dst.write_text(json.dumps(layouts, separators=(",", ":")))
        seals.append({"file": "pack/" + f, "sha256": sha(dst)})
        print(scope, flush=True)
    assert len(seals) == 100
    save(out / "pack-seal.csv", seals)
    save(out / "slots.csv", [counts])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
