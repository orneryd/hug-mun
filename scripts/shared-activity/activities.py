"""Provisional task membership. An activity is a retrieval address only."""

import re
from bisect import bisect_left
from collections import Counter, defaultdict

INSTRUCT = re.compile(
    r"\b(please|remember to|make sure|always|never|must|should|instead of|you (?:can|need to)|provide|include|compare|explain|show me|give me|use|follow|avoid)\b",
    re.IGNORECASE,
)
EXAMPLE = re.compile(
    r"\b(for (?:example|instance)|e\.g\.|example|suppose|imagine|such as|consider the|let.s say|illustrat\w*)\b",
    re.IGNORECASE,
)
DEPEND = re.compile(
    r"^\s*(?:and|also|then|now|that|this|it|those|these|they|what about|how about|what if|can you (?:also|expand)|instead|another|so|actually|but)\b",
    re.IGNORECASE,
)


def describe(text, reply, has_action):
    labels = []
    if reply:
        labels.append("reply")
    if INSTRUCT.search(text):
        labels.append("instruction")
    if EXAMPLE.search(text):
        labels.append("example")
    if has_action:
        labels.append("action")
    if DEPEND.search(text):
        labels.append("dependent")
    return labels


def tasks(sections, terms, labels, replies):
    """Connect local exchanges. Features of earlier replies may support later short turns."""
    out = []
    for block in sections:
        local = []
        last = 0
        for k in block:
            words = terms[k]
            eligible = []
            for i, (ids, features) in enumerate(local):
                overlap = len(words & features)
                if overlap >= 2:
                    eligible.append((overlap, i))
            if eligible:
                idx = max(eligible)[1]
            elif local and (
                {"dependent", "example"} & set(labels[k])
                or (
                    local[last][1] & words
                    and (
                        "instruction" in labels[local[last][0][-1]]
                        or "instruction" in labels[k]
                    )
                )
            ):
                idx = last
            else:
                idx = len(local)
                local.append(([], set()))
            last = idx
            ids, features = local[idx]
            ids.append(k)
            features.update(words)
            if k in replies:
                features.update(terms[replies[k]])
        for ids, _ in local:
            out.append([j for k in ids for j in (k, replies.get(k)) if j])
    return out


def index_tasks(groups, terms):
    post = defaultdict(set)
    for i, group in enumerate(groups):
        for k in group:
            for term in terms[k]:
                post[term].add(i)
    return post


def bridge(anchors, post, features):
    """One hop only. Multiple terms must be witnessed by the same anchor."""
    found = set(anchors)
    for i in anchors:
        counts = Counter(j for key in features[i] for j in post[key])
        found.update(j for j, n in counts.items() if n >= 2)
    return found


def neighbors(pool, added, pivots, positions):
    """Replace exactly the added group sizes by the nearest eligible groups."""
    sizes = Counter()
    options = defaultdict(list)
    pivots = sorted(positions[k] for k in pivots)

    def dist(k):
        pos = positions[k]
        i = bisect_left(pivots, pos)
        return min(
            (abs(a - pos) for a in pivots[max(0, i - 1) : i + 1]),
            default=len(positions),
        )

    for group in pool:
        if group & added:
            assert group <= added
            sizes[len(group)] += 1
        options[len(group)].append(group)
    result = set()
    for n, count in sizes.items():

        def score(g):
            return min(dist(k) for k in g), min(positions[k] for k in g)

        result.update(*sorted(options[n], key=score)[:count])
    assert len(result) == len(added)
    return result
