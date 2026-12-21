"""Read the two axes side by side, with original record addresses and unresolved flags."""

import json
import sys
from collections import Counter
from pathlib import Path

from measure import save
from reply_score import tables


def project(graph, chosen):
    mentioned = [
        (i, x)
        for i, bucket in enumerate(graph["episodes"])
        for x in bucket
        if x in chosen
    ]
    assert len(mentioned) == len(chosen)
    days = []
    for label, group in zip(graph["dates"] or [], graph["claims"] or [], strict=True):
        addresses = [x for x in group if x in chosen]
        if addresses:
            days.append([label, addresses])
    has_claim = {x for _, group in days for x in group}
    return {
        "mentions": mentioned,
        "day_claims": days,
        "no_eligible_day": [x for _, x in mentioned if x not in has_claim],
        "value": None,
        "next": "bind_activity_and_review_claim",
    }


def run(s, out):
    archive = tables(s / "claim-anchors-v1/verified", "exchanges.jsonl")
    selections = tables(out, "additions.jsonl")
    counts = {k: Counter() for k in ("guided", "archive")}
    with (out / "axes.jsonl").open("x") as f:
        for record in (out / "native.jsonl").read_text().splitlines():
            g = json.loads(record)
            k = g["scope"]
            available = {x for b in (g["claims"] or []) for x in b}
            for j, (hit, back, add) in enumerate(
                zip(g["answers"], archive.pop(k), selections.pop(k), strict=True)
            ):
                for name, core in [
                    ("guided", hit["guided"]),
                    ("archive", back["back"]),
                ]:
                    n = len(add[name]["day"]) // 2
                    seen = set(core)
                    size = len(available - seen)
                    counts[name].update(
                        queries=1,
                        slots=n,
                        no_slots=int(n == 0),
                        no_day_left=int(size == 0 and n > 0),
                        short=int(size < n),
                        same_as_dense=int(add[name]["day"] == add[name]["dense"]),
                    )
                r = project(g, set(hit["guided"]) | set(add["guided"]["episode"]))
                print(json.dumps(dict(scope=k, position=j + 1, **r)), file=f)
    assert not selections and not archive
    save(out / "availability.csv", [dict(pool=k, **v) for k, v in counts.items()])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
