"""A preview never supplies a direction. Only opened reports carry alternatives."""

import json
from collections import Counter, defaultdict

from cursor import wire
from examples import NOTES
from incident_cursor import deliver, grade, options
from incident_follow import propose
from measure import save
from read_slot import words
from reports import table

from span_index import Index, excerpt


def reports(native, out, continuation=None):
    raw = table(NOTES / "reports.csv")
    rows = []
    metrics = defaultdict(Counter)
    for case in propose(native):
        src = case["source"]
        links = options(case)
        order = sorted(links, key=lambda k: (int(raw[k]["received"]), k))
        front = [k for k, _ in case["reads"]["graph"]]
        order = list(dict.fromkeys(front + order))
        records = {
            k: [k, raw[k]["source"], int(raw[k]["received"]), raw[k]["text"]]
            for k in [src] + order
        }
        if case["stage"] == "arrival":
            assert all(row[2] <= records[src][2] for row in records.values())
        idx = Index(records, {k: src for k in order})
        payloads = {k: wire([records[k], *links[k]]) for k in order}
        payloads[src] = wire(["seed", records[src]])
        idx.price = {k: len(data) for k, data in payloads.items()}
        query = words(raw[src]["text"])
        for cap in (512, 1024):
            arms = idx.select(
                query,
                idx.lookup(query),
                order,
                order,
                {k: i + 1 for i, k in enumerate(order)},
                [src],
                cap,
                graph=True,
            )
            receipt, _ = deliver(raw, case, cap, "receipt")
            arms["receipt"] = {
                "opened": [src]
                + [json.loads(x)[0][0] for x in receipt.splitlines()[1:]],
                "spans": [],
                "preview": 0,
                "bytes": len(receipt),
            }
            allowances = {a: 0 for a in arms}
            if continuation:
                arms, allowances = continuation(
                    arms, cap, 512, records, idx.parents, idx.price
                )
            for arm, p in arms.items():
                assert p["opened"][0] == src
                full = b"".join(payloads[k] for k in p["opened"])
                if arm in ("protected", "receipt"):
                    reference, _ = deliver(
                        raw, case, cap, "local" if arm == "protected" else arm
                    )
                    assert reference == full
                partial = sum(
                    len(excerpt(records[k], src, l, r)) for k, l, r in p["spans"]
                )
                assert (
                    partial == p["preview"]
                    and partial + len(full) == p["bytes"] <= cap + allowances[arm]
                )
                metrics[case["stage"], cap, arm].update(
                    n=1,
                    previews=len(p["spans"]),
                    preview_bytes=partial,
                    reopened=sum(k in p["opened"] for k, _, _ in p["spans"]),
                )
                rows.append(
                    {
                        "stage": case["stage"],
                        "source": src,
                        "cap": cap,
                        "arm": arm,
                        "links": {k: links[k] for k in p["opened"][1:]},
                        "overflow": False,
                        "bytes": p["bytes"],
                        "decision": None,
                    }
                )
    assert len(rows) == 18 * 3 * 2 * len(arms)
    (out / "incidents.json").write_text(json.dumps(rows, sort_keys=True))
    save(
        out / "report_cost.csv",
        [dict(stage=t, cap=b, arm=a, **v) for (t, b, a), v in metrics.items()],
    )
    grade(out)
