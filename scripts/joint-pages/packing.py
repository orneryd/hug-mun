"""Rearrange two tentative payloads. All costs and addresses belong to one snapshot."""

from dataclasses import dataclass
from functools import lru_cache

POLICIES = {
    "joint": (True, ("pair", "timeline")),
    "last": (False, ("pair", "timeline")),
    "joint_single": (True, ()),
    "last_single": (False, ()),
    "joint_keep": (True, None),
    "last_keep": (False, None),
    "pair_keep": (True, ("pair",)),
    "timeline_keep": (True, ("timeline",)),
    "no_guide": (True, ("pair", "timeline")),
}


@dataclass(frozen=True)
class Offer:
    key: str
    add: frozenset
    anchors: frozenset
    header: int


def protections(old, pool, edges):
    return {
        kind: {
            k
            for k in pool
            if any(t == kind and peer in old for t, peer in edges.get(k, ()))
        }
        for kind in ("pair", "timeline")
    }


def partition(left, right, fees, locked, limit):
    """Maximize bytes on the left. Break ties deterministically, preferring old residents."""
    stay = left & locked
    room = limit - sum(fees[x] for x in stay)
    if room < 0:
        raise ValueError("old page exceeds its limit")
    mask = (1 << (room + 1)) - 1
    reached = 1
    steps = []
    for x in sorted(left - locked) + sorted(right - locked):
        nxt = reached | ((reached << fees[x]) & mask)
        if nxt != reached:
            steps.append((x, reached))
            reached = nxt
        if reached.bit_length() == room + 1:
            break
    target = reached.bit_length() - 1
    chosen = set(stay)
    for k, prior in reversed(steps):
        if not ((prior >> target) & 1):
            chosen.add(k)
            target -= fees[k]
    assert target == 0 and chosen & locked == stay
    return frozenset(chosen)


class Pages:
    def __init__(self, left, right, fees, headers, cap, locked, pinned, links):
        self.left = frozenset(left)
        self.right = frozenset(right)
        self.old = self.left | self.right
        self.fees = fees
        self.cap = cap
        self.headers = headers
        self.pinned = pinned
        self.links = links
        self.locked = locked
        self.total = self.cost(self.old)
        assert not self.left & self.right
        assert all(
            self.cost(p) + h <= cap
            for p, h in zip((self.left, self.right), headers, strict=True)
        )
        self.split = lru_cache(maxsize=256)(self._split)

    def cost(self, keys):
        return sum(self.fees[k] for k in keys)

    def _split(self, drop, anchors):
        return partition(
            self.left - drop,
            self.right - drop,
            self.fees,
            self.locked | anchors,
            self.cap - self.headers[0],
        )

    def pack(self, queue, ranks, policy):
        joint, kinds = POLICIES[policy]
        protected = set(self.pinned)
        if kinds is None:
            protected.update(self.old)
        else:
            for kind in kinds:
                protected.update(self.links[kind])
        movable = (self.old if joint else self.right) - protected
        drops = sorted(movable, key=lambda x: (ranks[x], x))
        for swapping in (False, True):
            if swapping and not drops:
                break
            for offer in queue:
                k = offer.key
                assert k in offer.add and not (offer.add & self.old)
                need = self.cost(offer.add)
                excess = (
                    self.total + need + self.headers[0] + offer.header - 2 * self.cap
                )
                if not swapping and excess > 0:
                    continue
                for removed in drops if swapping else [None]:
                    if removed is not None:
                        if ranks[removed] >= ranks[k]:
                            break
                        if removed in offer.anchors or self.fees[removed] < excess:
                            continue
                    drop = frozenset() if removed is None else frozenset([removed])
                    remain = self.old - drop
                    left = self.left - drop
                    right = (remain - left) | offer.add
                    if self.cost(right) + offer.header > self.cap:
                        if not joint:
                            continue
                        left = self.split(drop, offer.anchors & self.old)
                        right = (remain - left) | offer.add
                    if self.cost(right) + offer.header > self.cap:
                        continue
                    if self.left and not left:
                        continue
                    assert not drop & (protected | offer.anchors)
                    assert not left & right and left | right == remain | offer.add
                    assert self.cost(left) + self.headers[0] <= self.cap
                    assert (left ^ self.left).isdisjoint(
                        (self.locked | offer.anchors) - drop
                    )
                    return (
                        k,
                        left,
                        right,
                        (
                            self.headers[0] + self.cost(left),
                            offer.header + self.cost(right),
                        ),
                    )
        return (
            None,
            self.left,
            self.right,
            (
                self.headers[0] + self.cost(self.left),
                self.headers[1] + self.cost(self.right),
            ),
        )
