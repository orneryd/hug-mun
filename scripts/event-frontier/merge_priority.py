"""Four priority slots. Remaining lexical candidates keep their relative order."""

from protect import votes


def event_order(evidence, base, boost):
    def order(k):
        roles, times, overlap = evidence[k][0]
        return (-roles, -times, -overlap, -base[k] - boost.get(k, 0), k)

    return sorted(evidence, key=order)


def blend(lexical, events, mode):
    if mode in ("neutral_pair", "lex_four"):
        return lexical[:4]
    if mode == "late":
        events = [k for k in events if k in lexical[:4]]
    left, right = votes(lexical), votes(events)

    def rank(k):
        a = left.get(k, 0)
        return (-a - right.get(k, 0), -a, k)

    chosen = sorted(left.keys() | right.keys(), key=rank)[:4]
    if mode == "reserve" and events and events[0] not in chosen:
        chosen = chosen[:3] + [events[0]]
    return chosen


def arrange(lexical, events, mode, score, *, promote=()):
    front = blend(lexical, events, mode)
    if promote:
        front = (list(promote) + [k for k in front if k not in promote])[:4]
    # Only an event-only proposal needs a purchase score. Give it one lexical
    # point above the route vote, preserving all old scores, fees and pins.
    for k in front:
        if k not in lexical:
            score[k] += 10**9
    if mode in ("lex_four", "fused_four"):
        return front
    selected = set(front)
    return front + [k for k in lexical if k not in selected]
