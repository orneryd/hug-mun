"""Whole-record query closure. Only edges admitted for this request can expand it."""

import re
from collections import defaultdict
from itertools import pairwise


class Scope:
    def __init__(self, ids, pairs, groups, revisions):
        self.ids = frozenset(ids)
        self.edges = defaultdict(list)

        def link(a, b, kind):
            if a not in self.ids or b not in self.ids or a == b:
                raise ValueError("unbound endpoint")
            self.edges[a].append((b, kind))
            self.edges[b].append((a, kind))

        for a, b in pairs:
            link(a, b, "pair")
        for a, members in groups.items():
            if (
                a not in self.ids
                or a not in members
                or groups.get(members[0]) != members
            ):
                raise ValueError("invalid dispute")
            if a == members[0]:
                if any(groups.get(k) != members for k in members):
                    raise ValueError("incomplete dispute")
                for b in members[1:]:
                    link(a, b, "dispute")
        for a, others in revisions.items():
            for b in others:
                if a not in revisions.get(b, ()):
                    raise ValueError("asymmetric correction cue")
                if a < b:
                    link(a, b, "revision")

    def expand(self, seeds, streams, skip=()):
        found = set(seeds)
        if not found <= self.ids:
            raise ValueError("seed outside snapshot")
        temporal = defaultdict(list)
        for ids in streams:
            if not self.ids.issuperset(ids) or len(ids) != len(set(ids)):
                raise ValueError("invalid timeline")
            for a, b in pairwise(ids):
                temporal[a].append((b, "timeline"))
                temporal[b].append((a, "timeline"))
        frontier = sorted(found)
        steps = 0
        while frontier:
            fresh = []
            for a in frontier:
                for edges in (self.edges.get(a, ()), temporal.get(a, ())):
                    for b, kind in edges:
                        if kind not in skip and b not in found:
                            found.add(b)
                            fresh.append(b)
            if fresh:
                steps += 1
            frontier = fresh
        return found, steps


def named_streams(streams, text):
    normalized = " ".join(text.casefold().split())
    # Index by the complete normalized surface form, preserving punctuation boundaries.
    words = set(re.findall(r"\w+", normalized))
    return [
        row["ids"]
        for row in streams
        if row["first"] in words
        and re.search(r"(?<!\w)" + re.escape(row["form"]) + r"(?!\w)", normalized)
    ]


def indexed(streams):
    out = []
    for row in streams:
        m = re.search(r"\w+", row["form"])
        if m:
            out.append(dict(row, first=m[0]))
    return out
