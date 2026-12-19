"""Check additional fictional sightings without recursive identification."""

from agreement_routes import possible, shortest
from clauses import csv_rows
from measure import save
from requery import assign, permit
from specialist_extract import fictional


def times(obs, vehicle, cut, anchors, dist):
    if obs["minute"] < 0 or not obs["place"]:
        return set()
    # One feasible minute must satisfy all known reference anchors.
    return {
        t
        for t in range(
            max(0, obs["minute"] - 1), min(obs["minute"] + 1, obs["received"]) + 1
        )
        if all(
            dist[obs["place"], loc] <= abs(t - at)
            for v, _, loc, at, received in anchors
            if v == vehicle and received <= cut
        )
    }


def narrow(when, others, dist, place):
    return {
        t
        for t in when
        if all(
            any(abs(t - u) >= dist[place, other] for u in minutes)
            for other, minutes in others
        )
    }


def replay(s, notes, prior, out):
    reports, spec = fictional(notes / "temporal-agreement")
    raw = {
        r["id"]: r
        for r in csv_rows(
            s / "temporal-specialists-v1/police/full/output/checked-timeline.csv"
        )
    }
    tags = {
        (r["report"], r["arm"]): r
        for r in csv_rows(notes / "temporal-actions/results/routes.csv")
    }
    old = {
        (r["report"], r["cut"]): r
        for r in csv_rows(prior / "output/clocks.csv")
        if r["clock"] == "observed"
    }
    anchors = spec["anchors"]
    dist = shortest(spec["minimum_minutes_undirected"])
    last = max([a[-1] for a in anchors] + [int(r["received"]) for r in reports])
    checks = []
    choices = []
    rows = []
    for r in reports:
        target = r["id"]
        for label, cut in [("arrival", int(r["received"])), ("final", last)]:
            obs = {}
            for j, z in raw.items():
                if int(z["received"]) > cut:
                    continue
                assert int(z["received"]) == int(
                    next(v["received"] for v in reports if v["id"] == j)
                )
                obs[j] = {
                    "received": int(z["received"]),
                    "place": z["place"],
                    "pattern": tags[j, label]["checked"],
                    "minute": int(z["minute"]),
                }
            x = obs[target]
            options = possible(x, anchors, dist, cut, True)
            before = options or []
            assert len(before) <= 3 and before == old[target, label]["options"].split()
            witnesses = {v: [] for v in before}
            for j, z in obs.items():
                ids = possible(z, anchors, dist, cut, False)
                feasible = possible(z, anchors, dist, cut, True)
                gate = {
                    "target": target,
                    "witness": j,
                    "received": z["received"],
                    "cut": cut,
                    "relay": tags[j, label]["origin"] == "relay",
                    "symbols": len(z["pattern"].replace("?", "")),
                    "uniqueTag": len(ids) == 1,
                    "feasible": bool(feasible),
                }
                checks.append(gate)
                if permit(gate) and ids[0] in witnesses:
                    witnesses[ids[0]].append(
                        (z["place"], times(z, ids[0], cut, anchors, dist))
                    )
            after = [
                v
                for v in before
                if narrow(
                    times(x, v, cut, anchors, dist), witnesses[v], dist, x["place"]
                )
            ]
            assert set(after) <= set(before)
            for arm, pool in [("first", before), ("event", after)]:
                nums = [[int(v[1:]) for v in ids] for ids in [before, pool]]
                choices.append(nums)
                answer = assign(*nums)
                reason = (
                    "unknown"
                    if options is None
                    else "conflict"
                    if not pool
                    else "ambiguous"
                    if len(pool) > 1
                    else "accepted"
                )
                if arm == "first":
                    assert reason == old[target, label]["reason"]
                rows.append(
                    {
                        "report": target,
                        "cut": label,
                        "arm": arm,
                        "options": " ".join(pool),
                        "links": sum(map(len, witnesses.values()))
                        if arm == "event"
                        else 0,
                        "answer": f"v{answer}" if answer else "",
                        "reason": reason,
                    }
                )
    assert len(rows) == 80
    save(out / "reports.csv", rows)
    return checks, choices
