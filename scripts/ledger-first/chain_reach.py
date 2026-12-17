"""Post hoc, budget-free reach on the ingestion reference graph. No prompting."""

import json
from collections import deque

from chain_ingest import key, topic
from measure import diagnostic, sha


def tracks(file, expected, paths):
    assert sha(file) == expected
    links = {}
    last = {}
    with file.open() as rows:
        for raw in rows:
            record = json.loads(raw)
            k = key(record["src"], record["start"])
            target = topic(record["target"])
            before = last.get(target)
            links[k] = [before, None]
            if before:
                links[before][1] = k
            if target:
                last[target] = k
    # All links read by the one-hop probe have to agree, in both directions.
    for k, v in paths.items():
        assert links[k] == [v["Earlier"] or None, v["Later"] or None]
    return links


def distances(links, seeds):
    dist = dict.fromkeys(seeds, 0)
    pending = deque(dist)
    while pending:
        cur = pending.popleft()
        for other in links[cur]:
            if other and other not in dist:
                dist[other] = dist[cur] + 1
                pending.append(other)
    return dist


def reach(links, seeds, q, turns):
    dist = distances(links, seeds)

    # Even unlimited walks cannot recover a report absent from the parser.
    # A report needs an incident link or a direct hit to be reached by this policy.
    def covered(keys):
        ids = {"u" + k[1:].split(".")[0] for k in keys}
        return diagnostic("event_ordering", q, turns, ids)[2]

    parsed = covered(links)
    connected = covered(k for k, edges in links.items() if any(edges) or k in dist)
    for depth in (0, 1, 2, 4, 8, None):
        keys = [k for k, d in dist.items() if depth is None or d <= depth]
        ids = {"u" + k[1:].split(".")[0] for k in keys}
        status, n, hit, _ = diagnostic("event_ordering", q, turns, ids)
        assert hit <= connected <= parsed <= n
        yield {
            "any_parsed": parsed,
            "connected_or_direct": connected,
            "depth": depth if depth is not None else "all",
            "status": status,
            "groups": n,
            "hit": hit,
            "sources": len(ids),
            "clauses": len(keys),
        }
