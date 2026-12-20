"""Blind mention history. Links never confer factual status."""

import re
from collections import Counter, defaultdict
from itertools import pairwise

from independent_search import terms
from measured_spans import topics

RECAP = re.compile(
    r"\b(?:recap|summari[sz]\w*|to sum up|as (?:i|we|you) (?:said|mentioned|discussed)|earlier (?:i|we) (?:said|discussed)|in short|in summary|previously (?:said|mentioned|discussed))\b",
    re.IGNORECASE,
)
RELAY = re.compile(
    r"\b(?:only repeating|relaying|quoting|passing (?:along|on)|forwarding)\b",
    re.IGNORECASE,
)


def fields(text):
    """Ignore code and trailing annotation in the index only."""
    words = terms(text.split("->->", 1)[0])
    allowed = topics(text)
    ordered = [w for w in words if w in allowed]
    return {tuple(sorted(p)) for p in pairwise(ordered)} | {
        tuple(sorted(p)) for p in zip(ordered, ordered[2:])
    }


class History:
    def __init__(self):
        self.first = {}
        self.latest = {}
        self.links = defaultdict(list)
        self.roles = {}
        self.counts = Counter()

    def ingest(self, key, parts):
        if key in self.roles:
            raise ValueError("duplicate source")
        self.roles[key] = []
        pending = {}
        code = False
        for j, r in enumerate(parts):
            text = r[2]
            fence = text.count("```")
            quoted = code or bool(fence)
            if fence % 2:
                code = not code
            addr = key, j
            if quoted:
                role = "code"
            else:
                relay = RELAY.search(text)
                recap = RECAP.search(text)
                keys = sorted(fields(text))
                matches = 0
                for pair in keys:
                    if pair in self.first:
                        matches += 1
                        self.links[key].append((addr, self.first[pair], pair, "first"))
                        if self.first[pair] != self.latest[pair]:
                            self.links[key].append(
                                (addr, self.latest[pair], pair, "previous")
                            )
                    if not (relay or recap):
                        pending.setdefault(pair, addr)
                if relay:
                    role = "relay"
                elif recap:
                    role = "recap"
                elif matches:
                    role = "followup"
                else:
                    role = "new" if keys else "unbound"
            self.roles[key].append(role)
            self.counts[role] += 1
        for pair, addr in pending.items():
            self.first.setdefault(pair, addr)
            self.latest[pair] = addr
