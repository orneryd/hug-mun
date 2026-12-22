"""Rank source groups. A witness changes priority only, never admission or truth."""

from typing import NamedTuple

from contribution import GROUPS, OUT, REV, TOKEN, request

FIELDS = (
    "action",
    "actor",
    "object",
    "date",
    "duration",
    "quantity",
    "price",
    "outcome",
    "revision",
    "site",
    "plate",
    "before",
    "after",
)
BITS = {s: 1 << i for i, s in enumerate(FIELDS)}


def mask(names):
    return sum(BITS[k] for k in set(names))


def requested(text):
    words, types = request(text)
    raw = set(TOKEN.findall(text.lower()))
    roles = {"action"} if words else set()
    if "who" in raw or "whose" in raw:
        roles.add("actor")
    if "what" in raw or "which" in raw:
        roles.add("object")
    if "time" in types:
        roles.add("date")
    if raw & {
        "duration",
        "lasted",
        "long",
        "days",
        "weeks",
        "months",
        "hours",
        "minutes",
    }:
        roles.add("duration")
    if "quantity" in types:
        roles.add("quantity")
    if raw & {
        "cost",
        "costs",
        "price",
        "pay",
        "paid",
        "spend",
        "spent",
        "budget",
        "dollars",
    }:
        roles.add("price")
    if raw & (GROUPS["outcome"] - {"did"}):
        roles.add("outcome")
    if "revision" in types:
        roles.add("revision")
    return mask(roles)


def actions(text, frames, vocab):
    signals = []
    for lo, hi, start, end, lemma, actor, obj, flags in frames:
        if "question" in flags:
            continue
        assert 0 <= lo <= start < end <= hi <= len(text)
        terms = vocab.intersection(TOKEN.findall(text[lo:hi].lower()))
        if not terms:
            continue
        roles = {"action"}
        for k, span in [("actor", actor), ("object", obj)]:
            if (
                span
                and lo <= span[0] < span[1] <= hi
                and text[slice(*span)].lower()
                not in {"he", "she", "it", "they", "them", "this", "that"}
            ):
                roles.add(k)
        verb = text[start:end].lower()
        if verb in OUT:
            roles.add("outcome")
        if verb in REV or lemma in {
            "revise",
            "correct",
            "reschedule",
            "change",
            "update",
        }:
            roles.add("revision")
        signals.append(
            (terms, mask(roles), not set(flags) & {"negative_cue", "modal_cue"})
        )
    return signals


def measure_field(unit, value):
    dim = unit.partition("@")[0]
    if dim in {"calendar", "clock"}:
        return BITS["date"], not str(value).startswith("?")
    if dim in {"dollar", "USD", "EUR", "GBP"}:
        return mask(["price", "quantity"]), True
    if dim in {"s", "week", "year", "month"}:
        return mask(["duration", "quantity"]), True
    if dim == "identifier":
        return 0, False
    return BITS["quantity"], True


class Group(NamedTuple):
    ids: tuple
    score: int
    guided: int
    hints: int
    witness: int
    near: bool


def schedule(groups, goal, policy):
    """Lazy greedy ordering. Missing roles only shrink, so stale scores are upper bounds."""
    import heapq

    if policy not in POLICIES:
        raise ValueError(policy)
    progressive = policy in ("dynamic", "no_guide")

    def key(i, left):
        g = groups[i]
        strength = g.score + (0 if policy == "no_guide" else g.guided)
        if policy not in ("lexical",):
            strength += 3 * (g.hints & left).bit_count()
        return (int(policy == "neighbors" and not g.near), -strength, i)

    heap = [key(i, goal) for i in range(len(groups))]
    heapq.heapify(heap)
    left = goal
    output = []
    stop = 0
    steps = 0
    while heap:
        item = heap[0]
        i = item[2]
        if progressive and left != goal:
            now = key(i, left)
            if item != now:
                assert now > item
                heapq.heapreplace(heap, now)
                continue
        heapq.heappop(heap)
        output.append(i)
        new = left & ~groups[i].witness
        if new != left:
            steps += 1
            if not new:
                stop = len(output)
        left = new
    return output, stop, left, steps


POLICIES = ("dynamic", "frozen", "lexical", "neighbors", "no_guide")
