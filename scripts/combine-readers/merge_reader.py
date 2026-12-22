"""One shared price ceiling for independent, source-linked proposals."""

from collections import Counter
from typing import NamedTuple

from owner_rank import merit

ARMS = (
    "combined",
    "no_tie",
    "no_boost",
    "require_guided",
    "keep_reply",
    "same_threshold",
    "penalty",
    "one_more",
    "compact",
    "pair_alone",
    "rebuild",
)


class Signal(NamedTuple):
    left: int
    right: int
    weak: int
    qualifies: bool


def signal(parent, reply):
    return Signal(
        parent.peak,
        reply.answer,
        reply.peak,
        bool(merit("reply", parent, reply, "neutral_pair")),
    )


def strength(s):
    return min(4, s.left) + min(4, s.right)


def affinity(role, s):
    if role == "user":
        return s.left
    if role == "reply":
        return s.right
    if role == "both":
        return min(s.left, s.right)
    return 0


def retain(arm, s):
    if arm in ("same_threshold", "penalty"):
        return s.qualifies
    if arm == "keep_reply":
        return bool(s.weak)
    return bool(s.weak or s.left)


def choose(
    arm,
    role,
    signals,
    candidates,
    movable,
    pins,
    fees,
    spare,
    spent,
    hits,
    rank,
    boost,
    limit=8000,
):
    """Rank, tentatively refund, and commit only complete replacements."""
    cap = min(limit, 2000) if arm == "compact" else limit
    assert 0 <= spent <= cap and spare >= 0 and not candidates & movable

    def route(k):
        return rank[k] + (0 if arm == "no_boost" else boost.get(k, 0))

    def bid(k):
        s = signals[k]
        cue = 0 if arm == "no_tie" else affinity(role, s)
        return (-strength(s), -cue, -route(k), k)

    queue = sorted(
        (
            k
            for k in candidates
            if signals[k].qualifies and (arm != "require_guided" or k in hits)
        ),
        key=bid,
    )

    def risk(k):
        s = signals[k]
        return int(bool(s.weak)) + int(bool(s.left))

    left = sorted(
        (k for k in movable - pins if not retain(arm, signals[k])),
        key=lambda k: (risk(k), route(k), k),
    )
    take = []
    drop = []
    stats = Counter(qualified=len(queue), open_slots=len(left))
    for k in queue:
        if fees[k] + spent > cap:
            stats["cap"] += 1
            continue
        room = spare
        loss = 0
        count = 0
        for old in left:
            if room >= fees[k]:
                break
            loss += 1 + (risk(old) if arm == "penalty" else 0)
            room += fees[old]
            count += 1
        if room < fees[k]:
            stats["space"] += 1
            continue
        if strength(signals[k]) <= loss:
            stats["margin"] += 1
            continue
        spent += fees[k]
        spare = room - fees[k]
        take.append(k)
        drop.extend(left[:count])
        left = left[count:]
        if arm == "one_more":
            break
    assert len(set(drop)) == len(drop) and not set(drop) & pins
    assert all(not retain(arm, signals[k]) for k in drop)
    return take, drop, stats
