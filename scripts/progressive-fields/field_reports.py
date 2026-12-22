"""Progress through the published study's fictional candidates, never merge vehicles."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from closure import Scope
from examples import NOTES
from fiction import police
from matching import components
from measure import save
from reports import table
from schedule_reads import POLICIES, Group, mask, schedule
from selection import verified


def signals(src, other):
    pairs = [
        (a, b)
        for a, b in zip(src["pattern"], other["pattern"], strict=True)
        if "?" not in (a, b)
    ]
    matching = sum(a == b for a, b in pairs)
    conflict = any(a != b for a, b in pairs)
    tags = set()
    if matching:
        tags.add("plate")
    if other["site"]:
        tags.add("site")
    a, b = src["minute"], other["minute"]
    if a is not None and b is not None:
        gap = int(src["basis"] == "approximate") + int(other["basis"] == "approximate")
        if b < a - gap:
            tags.add("before")
        if b > a + gap:
            tags.add("after")
    return (
        matching * 2 - 3 * int(conflict),
        mask(tags),
        mask(tags) if matching and not conflict else 0,
    )


def run(s, x, p, w, out):
    slots = {
        (r["stage"], r["id"]): r
        for r in police.load(s / "evidence-stop-v1/native/control/fiction/slots.json")
    }
    raw = table(NOTES / "reports.csv")
    rows = [r for r in police.load(p / "trial/incidents.json") if r["arm"] == "broad"]
    assert len(rows) == 54
    orders = []
    for r in rows:
        stage, src = r["stage"], r["source"]
        name = f"fiction-{stage}-{src}.json"
        walks = police.load(x / "walks" / name)
        allowed = police.delivered(r)
        scope = Scope(
            police.load(w / "native" / name), verified(x, name, walks), {}, {}
        )
        assert allowed <= scope.ids
        guided = set(walks["reads"][0]["guided"])
        groups = []
        costs = {}
        for k in allowed:
            a = [k, raw[k]["source"], int(raw[k]["received"]), raw[k]["text"]]
            costs[k] = len(
                police.wire(
                    ["seed", a]
                    if k == src
                    else [a, *r["links"][k]]
                    if k in r["links"]
                    else ["context", a]
                )
            )
        assert sum(costs.values()) == r["bytes"]
        for g in components(scope, [], set()):
            if not allowed & g:
                continue
            assert g <= allowed
            score = 100 if src in g else 0
            hint = seen = 0
            for k in g:
                other = slots[stage, k]
                if k == src or other["origin"] != k:
                    continue
                pts, h, v = signals(slots[stage, src], other)
                score = max(score, pts)
                hint |= h
                seen |= v
            groups.append(
                Group(
                    tuple(sorted(g)), score, 4 * int(bool(g & guided)), hint, seen, True
                )
            )
        for arm in POLICIES:
            order, stop, left, steps = schedule(
                groups, mask({"plate", "site", "before", "after"}), arm
            )
            assert src in groups[order[0]].ids
            at = {}
            total = 0
            stop_at = 0
            for j, i in enumerate(order, 1):
                total += sum(costs[k] for k in groups[i].ids)
                for k in groups[i].ids:
                    at[k] = total
                if j == stop:
                    stop_at = total
            assert set(at) == allowed and total == r["bytes"]
            orders.append([stage, src, arm, at, total, stop_at, left, steps])
    (out / "view.json").write_bytes(police.wire(orders))
    (out / "incidents.json").write_bytes(police.wire(rows))
    pairs = [r for r in police.load(p / "trial/pairs.json") if r[0] == "broad"]
    (out / "pairs.json").write_bytes(police.wire(pairs))


def grade_views(out):
    from report_volume import grade_reports

    grade_reports(out)
    keys = table(NOTES / "routes-key.csv")
    stats = defaultdict(Counter)
    for stage, src, arm, at, total, stop, left, steps in police.load(out / "view.json"):
        ref = keys[src]
        need = [
            k
            for k in at
            if k != src
            and keys[k]["entity"] == ref["entity"]
            and keys[k]["origin"] == k
        ]
        until = max((at[k] for k in need), default=0)
        stats[stage, arm].update(
            views=1,
            with_peer=int(bool(need)),
            peer_count=len(need),
            changed_fields=steps,
            closed=int(bool(stop)),
            premature=int(0 < stop < until),
            bytes_to_peers=until,
            available_bytes=total if need else 0,
            other_before=sum(
                at[k] <= until and keys[k]["entity"] != ref["entity"] for k in at
            ),
        )
    save(
        out / "views.csv",
        [dict(stage=s, arm=a, **v) for (s, a), v in sorted(stats.items())],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
