"""Post-retrieval sensitivity only. No new candidates enter either page."""

from read_slot import state


def mask_effect(trace, pairs, need):
    label, hits = state(trace, "local", 96)
    if label != "candidate":
        return None
    ranks = {trace["evidence"][i][0] for i in hits}
    cited = {i for i, pair in enumerate(pairs) if need.intersection(pair)}
    assert cited
    free = set(range(len(pairs))) - cited
    if len(free) < len(cited):
        return "unmatched"
    mask = set()
    for i in sorted(cited):
        j = min(free, key=lambda t: (abs(i - t), t))
        mask.add(j)
        free.remove(j)
    return ranks <= cited, ranks <= mask, bool(ranks & cited)


def tally(c, effect):
    if effect is None:
        return
    skip = effect == "unmatched"
    c.update(
        n=1,
        skip=int(skip),
        cited_loss=int(not skip and effect[0]),
        control_loss=int(not skip and effect[1]),
        any_cited_exchange=int(not skip and effect[2]),
    )
