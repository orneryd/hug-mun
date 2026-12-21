"""Rank provisional evidence links. Positions are local to one authorized snapshot."""

from collections import defaultdict
from itertools import pairwise, zip_longest

from read_slot import words

ARMS = ("ordinary", "near", "participant", "activity", "semantic", "union")
SIZES = (4096, 32000)


def index(keys, groups, paths, frames):
    links = defaultdict(list)
    pos = {k: i for i, k in enumerate(keys)}
    for group, ids in zip(groups, paths, strict=True):
        assert ids == [x["id"] for x in group["items"]]
        assert 2 <= len(ids) <= 64 and all(pos[a] < pos[b] for a, b in pairwise(ids))
        tag = words(group["form"])
        for k in ids:
            links[k].append(("participant", tag, ids))
    acts = defaultdict(list)
    for k in keys:
        for verb in sorted({x[4].casefold() for x in frames[k]}):
            if verb and verb not in ("be", "have", "do", "get", "say", "go", "make"):
                acts[verb].append(k)
    for verb, ids in acts.items():
        if 2 <= len(ids) <= 64:
            tag = words(verb)
            for k in ids:
                links[k].append(("activity", tag, ids))
    for i, k in enumerate(keys):
        links[k].append(("near", frozenset(), keys[max(i - 3, 0) : i + 4]))
    return links


def choices(links, seeds, query, rank, eligible):
    """One best route per destination per seed. Do not count repeated words as votes."""
    terms = words(query)
    queues = defaultdict(list)
    for seed in seeds:
        score = defaultdict(dict)
        for kind, tag, members in links[seed]:
            weight = (bool(tag & terms), -len(members))
            for dest in members:
                if dest == seed or dest not in eligible:
                    continue
                for arm in (
                    [kind, "union"] if kind == "near" else [kind, "semantic", "union"]
                ):
                    old = score[arm].get(dest)
                    if old is None or weight > old:
                        score[arm][dest] = weight
        for arm, values in score.items():
            queues[arm].append(
                sorted(values, key=lambda d: (not values[d][0], -values[d][1], rank[d]))
            )
    return {
        a: list(
            dict.fromkeys(
                k for row in zip_longest(*queues[a]) for k in row if k is not None
            )
        )
        for a in ARMS
    }


def fuse(ordinary, path):
    """RRF on the unread list and up to 96 distinct destinations. Stable input ties."""
    votes = {k: 1 / (25 + j) for j, k in enumerate(path[:96])}
    if not votes:
        return ordinary
    rank = {k: j for j, k in enumerate(ordinary)}
    assert votes.keys() <= rank.keys()
    return sorted(ordinary, key=lambda k: -(1 / (25 + rank[k]) + votes.get(k, 0)))
