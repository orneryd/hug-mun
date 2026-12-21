"""Keep every direction for the same report together. No access beyond receipt."""

import json
from collections import Counter

from cursor import wire
from examples import NOTES
from incident_cursor import deliver, options
from incident_follow import propose
from prefix_limits import limits
from reports import table

from topics import ARMS, queues


def reports(native, out):
    raw = table(NOTES / "reports.csv")
    rows = []
    for case in propose(native):
        src = case["source"]
        links = options(case)
        data, _ = deliver(raw, case, 10**7, "local")
        fees = {}
        for i, line in enumerate(data.splitlines()):
            record = json.loads(line)
            k = record[0][0] if i else record[1][0]
            assert i or k == src
            if i:
                assert record[1:] == links[k]
            if case["stage"] == "arrival":
                assert int(raw[k]["received"]) <= int(raw[src]["received"])
            fees[k] = len(wire(record))
        assert len(fees) == 1 + len(links) and sum(fees.values()) == len(data)
        rank = {k: i for i, k in enumerate(fees) if k != src}
        groups = {k: tuple(map(bool, links[k])) for k in rank}
        # The graph read orders eligible reports. Each link has the seed as
        # its other endpoint. There are no approved candidate-to-candidate hops.
        idx = {"groups": groups, "paths": {}, "challenges": {}}
        orders = queues(rank, fees, idx, set(), {k: k for k in rank}, Counter())
        orders["wide"] = list(rank)
        orders["cost"] = sorted(rank, key=lambda k: rank[k] * fees[k])
        for arm in (*ARMS, "cost"):
            order = [src]
            for left in [1024 - fees[src]] + [512] * 4:
                assert left >= 0
                for k in orders[arm]:
                    if k not in order and fees[k] <= left:
                        left -= fees[k]
                        order.append(k)
            assert set(order) == fees.keys()
            for rate, seen, used in [
                *limits(order, fees, len(data)),
                (100, set(order), len(data)),
            ]:
                rows.append(
                    {
                        "stage": case["stage"],
                        "source": src,
                        "arm": arm,
                        "cap": rate,
                        "overflow": src not in seen,
                        "bytes": used,
                        "decision": None,
                        "links": {k: links[k] for k in sorted(seen) if k != src},
                    }
                )
    assert len(rows) == 54 * 7 * 4
    (out / "incidents.json").write_text(json.dumps(rows, sort_keys=True))


if __name__ == "__main__":
    import sys
    from pathlib import Path

    reports(*map(Path, sys.argv[1:]))
