"""Follow eligible fictional reports without inferring an open time direction."""

import json
from collections import Counter, defaultdict

from cursor import wire
from examples import NOTES
from incident_cursor import deliver, grade, options
from incident_follow import propose
from measure import save
from reports import table

from stop_read import DEPTH


def ready(links, seen, scope):
    required = {k for k, t in links.items() if scope == "all" or t[0]}
    return required <= seen


def reports(native, out):
    raw = table(NOTES / "reports.csv")
    counts = defaultdict(Counter)
    rows = []
    for case in propose(native):
        src = case["source"]
        links = options(case)
        order = sorted(links, key=lambda k: (int(raw[k]["received"]), k))
        front = [k for k, _ in case["reads"]["graph"]]
        order = list(dict.fromkeys(front + order))

        def payload(k, links=links):
            r = raw[k]
            return wire([[k, r["source"], int(r["received"]), r["text"]], *links[k]])

        costs = {k: len(payload(k)) for k in order}
        if case["stage"] == "arrival":
            assert all(
                int(raw[k]["received"]) <= int(raw[src]["received"]) for k in order
            )
        for cap in (512, 1024):
            first, _ = deliver(raw, case, cap, "local")
            opened = [json.loads(x)[0][0] for x in first.splitlines()[1:]]
            assert len(first) <= cap
            for mode, limit in (
                ("initial", 0),
                ("one", 1),
                ("conditional", DEPTH),
                ("all", DEPTH),
                ("full", DEPTH),
            ):
                seen = set(opened)
                sent = len(first)
                pages = 0
                for _ in range(limit):
                    if mode in ("all", "conditional") and ready(links, seen, mode):
                        break
                    left = 512
                    for k in order:
                        if k not in seen and costs[k] <= left:
                            left -= costs[k]
                            seen.add(k)
                    if left == 512:
                        break
                    pages += 1
                    sent += 512 - left
                assert sent <= cap + pages * 512
                counts[case["stage"], cap, mode].update(
                    n=1,
                    pages=pages,
                    complete_graph=int(ready(links, seen, "all")),
                    conditional_only=int(
                        ready(links, seen, "conditional")
                        and not ready(links, seen, "all")
                    ),
                    missing_open=sum(bool(links[k][1]) for k in set(order) - seen),
                    missing_undated=sum(bool(links[k][2]) for k in set(order) - seen),
                )
                rows.append(
                    {
                        "source": src,
                        "stage": case["stage"],
                        "cap": cap,
                        "arm": mode,
                        "links": {k: links[k] for k in sorted(seen)},
                        "overflow": False,
                        "bytes": sent,
                        "decision": None,
                    }
                )
    assert len(rows) == 540
    (out / "incidents.json").write_text(json.dumps(rows, sort_keys=True))
    save(
        out / "report_stops.csv",
        [dict(stage=t, cap=b, arm=a, **v) for (t, b, a), v in counts.items()],
    )
    grade(out)
