"""Change only queue ordering and the decision to accept its first fitting page."""

ARMS = (
    "guarded",
    "weighted",
    "union_guard",
    "strict",
    "rare_guard",
    "local_guard",
    "vote_guard",
)
ORDER = {
    "guarded": "weighted",
    "weighted": "weighted",
    "union_guard": "union",
    "strict": "weighted",
    "rare_guard": "rare",
    "local_guard": "local",
    "vote_guard": "no_vote",
}


def points(frequency_weight, types, agreement=True):
    if frequency_weight <= 0 or not 1 <= types <= 4:
        raise ValueError(
            "a positive inverse frequency and one to four types are required"
        )
    return 2 * (frequency_weight.bit_length() - 1) + (
        min(2, types - 1) if agreement else 0
    )


def ranked_paths(index, query, visible, pending, links, base, bonus):
    queues, joined, counts = index.query(query, visible, pending, links, base, bonus)
    # Removing the hop leaves the independent postings and prior rank intact.
    _, local, _ = index.query(query, set(), pending, {}, base, bonus)

    def ranked(hits, agreement=True, guide=True):
        return sorted(
            hits,
            key=lambda k: (
                -points(hits[k][2], hits[k][0], agreement),
                -base[k] - (bonus.get(k, 0) if guide else 0),
                k,
            ),
        )

    orders = {
        "weighted": ranked(joined),
        "union": queues["union"],
        "local": ranked(local),
        "no_vote": ranked(joined, guide=False),
        "rare": ranked(local, agreement=False),
    }
    assert all(set(keys) == joined.keys() for keys in orders.values())
    return orders, joined, local, counts


def exposed(index, query, old):
    typed, words = query
    return {k for w in (words | typed.keys()) for k in old.intersection(index.rows[w])}


def veto(policy, chosen, lost, matching, votes):
    if not lost or policy == "weighted":
        return ""
    if policy == "strict":
        return "absolute"
    if lost & matching:
        return "overlap"
    if not chosen or votes[chosen] <= sum(votes[k] for k in lost):
        return "votes"
    return ""
