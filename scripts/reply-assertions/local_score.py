"""Use the clause boundary from ledger-first/endpoint_refs.py without its model imports."""

import re
from typing import NamedTuple

from contribution import contribution, features

BOUNDARY = re.compile(r"\n+|(?<=[.!?;])\s+")


def parts(text):
    return [v.strip() for v in BOUNDARY.split(text) if v.strip()]


class Peak(NamedTuple):
    best: int
    first: int
    local: int
    index: int


def score(q, parent, units):
    best = first = local = 0
    where = -1
    contact = not q[0].isdisjoint(parent.words)
    for i, piece in enumerate(units):
        here = not q[0].isdisjoint(piece.words)
        if not (contact or here):
            continue
        value = contribution(q, parent, piece).total()
        if i == 0:
            first = value
        if value > best:
            where, best = i, value
        if here and value > local:
            local = value
    return Peak(best, first, local, where)


def prepare(text):
    return tuple(map(features, parts(text)))
