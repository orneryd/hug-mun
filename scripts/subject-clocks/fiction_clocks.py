"""Re-evaluate time relations separately from identity or source retrieval."""

import sys
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

from date_roles import relation
from examples import NOTES
from fiction import police
from measure import save
from reports import table


def clocks(slot, tick):
    n = slot["minute"]
    radius = int(slot["basis"] == "approximate")
    event = None if n is None else (n - radius, n + radius)
    return {"report": (tick, tick), "event": event}


def run(s, previous, w, out):
    path = s / "evidence-stop-v1/native/control/fiction/slots.json"
    slots = {(r["stage"], r["id"]): r for r in police.load(path)}
    reports = table(NOTES / "reports.csv")
    ticks = {k: int(r["received"]) for k, r in reports.items()}
    rows = [
        r for r in police.load(previous / "trial/incidents.json") if r["arm"] == "both"
    ]
    assert len(rows) == 54
    decisions = []
    for stage in ("arrival", "final", "later31"):
        ids = sorted(
            k for (t, k), v in slots.items() if t == stage and v["origin"] == k
        )
        assert len(ids) == 18
        shown = {}
        for row in rows:
            if row["stage"] != stage:
                continue
            src = row["source"]
            admitted = set(police.load(w / "native" / f"fiction-{stage}-{src}.json"))
            assert admitted == {
                k for k in reports if stage != "arrival" or ticks[k] <= ticks[src]
            }
            shown[src] = police.delivered(row)
            assert shown[src] <= admitted
        assert set(shown) == set(ids)
        for a, b in combinations(ids, 2):
            # At first joint availability use the later receipt's scope only.
            first, last = sorted((a, b), key=lambda k: (ticks[k], k))
            left, right = (clocks(slots[stage, k], ticks[k]) for k in (a, b))
            reached = first in shown[last] or (
                (stage != "arrival" or ticks[a] == ticks[b]) and last in shown[first]
            )
            decisions.append(
                [
                    stage,
                    a,
                    b,
                    reached,
                    relation("report", left, right),
                    relation("event", left, right),
                ]
            )
    (out / "pairs.json").write_bytes(police.wire(decisions))
    (out / "incidents.json").write_bytes(police.wire(rows))


def grade(out):
    labels = table(NOTES / "routes-key.csv")
    reports = table(NOTES / "reports.csv")
    counts = defaultdict(Counter)
    for stage, a, b, reached, report, event in police.load(out / "pairs.json"):
        for axis, source, field in (
            ("report", reports, "received"),
            ("event", labels, "truth_minute"),
        ):
            x, y = int(source[a][field]), int(source[b][field])
            want = (x > y) - (x < y)
            for mode, answer in (
                ("selected", report if axis == "report" else event),
                ("reversed", event if axis == "report" else report),
            ):
                for scope in ("available", "delivered"):
                    got = answer if scope == "available" or reached else None
                    counts[stage, axis, mode, scope].update(
                        pairs=1,
                        correct=int(got == want),
                        wrong=int(got is not None and got != want),
                        withheld=int(got is None),
                        unreached=int(not reached),
                    )
    save(
        out / "clocks.csv",
        [
            dict(stage=t, question=q, policy=m, scope=r, **v)
            for (t, q, m, r), v in counts.items()
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
