"""Aggregate score changes only after all complete-message choices are sealed."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from grade_cursor import bootstrap, score
from incident_cursor import grade, read
from measure import save
from read_slot import words

from select_reply import ARMS, share, weights


def reorder(raw, src, arm, order, encode, left):
    if arm in ("receipt", "local"):
        return order
    budget = left
    query = words(raw[src]["text"])
    hits = {k: query & words(raw[k]["text"]) for k in order}
    idf = weights(query, hits)
    total = sum(idf.values())
    pending = {k: i + 1 for i, k in enumerate(order)}
    covered = set()
    ranked = []
    while pending:

        def priority(k):
            support = share(hits[k] - covered, idf, total)
            return (pending[k] / (1 + 9 * support), pending[k])

        k = min(pending, key=priority)
        ranked.append(k)
        del pending[k]
        size = len(encode(k))
        if size <= left:
            left -= size
            if arm == "remaining":
                covered.update(hits[k])
    if arm == "retain":
        free = budget
        prefix = []
        for k in order:
            chunk = encode(k)
            if len(chunk) <= free:
                free -= len(chunk)
                if json.loads(chunk)[1]:
                    prefix.append(k)
        return prefix + [k for k in ranked if k not in prefix]
    return ranked


def diagnostic(need, got, grouped, keys):
    replies = {k: keys[grouped[k]] for k in need if k != keys[grouped[k]]}
    assert replies
    missing = set(replies) - got
    parents = need - got - set(replies)
    return {
        "n": 1,
        "replies": len(replies),
        "paired": sum(u in need for u in replies.values()),
        "complete": int(not missing and not parents),
        "missing_both": int(bool(missing and parents)),
        "missing_starter_only": int(bool(parents and not missing)),
        "missing_reply_only": int(bool(missing and not parents)),
        "missing_replies": len(missing),
        "parent_open": sum(replies[a] in got for a in missing),
    }


def run(s, native, out, arms=ARMS):
    changes = defaultdict(Counter)
    paired = defaultdict(Counter)

    roles = defaultdict(Counter)

    def audit(scope, cap, group, need, picked, packet, grouped, reader):
        baseline = need <= picked["size"]
        pair = need <= picked["pair"]
        for arm, got in picked.items():
            hit = need <= got
            if group == "nonuser":
                roles[cap, arm].update(diagnostic(need, got, grouped, reader.keys))
            for label in ("all", group):
                changes[cap, arm, label].update(
                    n=1,
                    cue=int(packet["cue"]),
                    lead=int(packet["lead"]),
                    gained=int(hit and not baseline),
                    lost=int(baseline and not hit),
                    recovered=int(pair and not baseline and hit),
                    new_pair_loss=int(pair and baseline and not hit),
                    opened_change=len(got) - len(picked["size"]),
                    linked=int(packet["linked"] > 0),
                    linked_changed=int(got != picked["missing"]),
                    different=int(got != picked["size"]),
                )
            for other in ("pair", "size", "missing"):
                paired[scope][cap, arm, other] += int(group == "nonuser") * (
                    int(hit) - int(need <= picked[other])
                )

    score(s, out, arms=arms, controls=("pair", "size", "missing", "whole"), audit=audit)
    save(
        out / "changes.csv",
        [dict(cap=c, arm=a, group=g, **v) for (c, a, g), v in changes.items()],
    )
    save(out / "roles.csv", [dict(cap=c, arm=a, **v) for (c, a), v in roles.items()])
    sub = out / "reply"
    sub.mkdir()
    bootstrap(paired, sub)
    (sub / "paired.csv").rename(out / "reply.csv")
    sub.rmdir()
    read(
        native,
        out,
        arms=("receipt", "local", "whole", "remaining", "retain"),
        reorder=reorder,
    )
    grade(out)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
