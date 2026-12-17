"""Post hoc support and repeated-source sensitivity. Never read labels in bind."""

import json

from measure import group_sources
from reader import load


def adjacent(root, scope):
    messages = dict(load(root / "inputs" / (scope + ".json")))
    spans = {}
    prev = None
    with (root / "parsed" / (scope + ".jsonl")).open() as f:
        for line in f:
            r = json.loads(line)
            t = r["src"]
            k = "e" + r["key"]
            older = prev if prev and spans[prev]["Turn"] == t else ""
            spans[k] = {
                "ID": k,
                "Turn": t,
                "Offset": r["start"],
                "Quote": messages[t][r["start"] : r["stop"]],
                "Previous": older,
                "Next": "",
            }
            if older:
                spans[older]["Next"] = k
            prev = k
    return spans


def bind(arms, paths, spans):
    direct, neighbors = arms["history"]
    base = set(arms["dual"][1])
    seen = set(direct)
    ordered = []
    for k in neighbors:
        add = [k]
        if k not in base:
            add.extend([spans[k]["Previous"], spans[k]["Next"]])
        for pos in add:
            if pos and pos not in seen:
                paths.setdefault(pos, spans[pos])
                seen.add(pos)
                ordered.append(pos)
    arms["support"] = direct, ordered


def sensitivity(q, turns, paths, chosen):
    options = [frozenset(x[0] for x in group if x) for group in group_sources(q, turns)]
    assert all(options) and len(set(chosen)) == len(chosen)
    picked = {f"u{paths[p]['Turn']}" for p in chosen}
    return len(set(options)), sum(bool(x & picked) for x in set(options))
