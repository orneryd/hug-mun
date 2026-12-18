"""Check alternative arguments for one affected claim at a time."""

from neighbor_trial import proof

ARMS = ("blanket", "version", "independent")


def leaf(version, origin):
    return {"version": version, "origin": origin}


def path(value, *leaves, ready=True):
    return {"value": value, "leaves": list(leaves), "ready": ready}


def case(cached, changed, paths):
    return {"cached": cached, "changed": changed, "paths": paths}


def scoped(key, cached, changed, arguments):
    return case(cached, changed, [p for claim, p in arguments if claim == key])


def decide(t, policy="independent"):
    """Original sources travel through copies, summaries and calculations."""
    if policy not in ARMS:
        raise ValueError(policy)
    if policy == "blanket" and t["changed"]:
        return "review"
    stale = {x["version"] for x in t["changed"]}
    roots = {x["origin"] for x in t["changed"]}
    live = set()
    sufficient = False
    for p in t["paths"]:
        versions = {x["version"] for x in p["leaves"]}
        if not p["ready"] or not versions or "" in versions or versions & stale:
            continue
        live.add(p["value"])
        origins = {x["origin"] for x in p["leaves"]}
        if p["value"] == t["cached"] and (
            policy == "version" or ("" not in roots | origins and not roots & origins)
        ):
            sufficient = True
    if live - {t["cached"]}:
        return "conflict" if t["cached"] in live else "recompute"
    return "keep" if sufficient else "review"


def outcome(t, want):
    decisions = {arm: decide(t, arm) for arm in ARMS}
    assert decisions["independent"] == want, (decisions, want)
    return {"expected": want, **decisions}


def check(cases):
    for i in range(0, len(cases), 1500):
        batch = cases[i : i + 1500]
        assert proof("Support", batch) == [decide(t) for t in batch]


def summarize(rows, field):
    for name in sorted({r[field] for r in rows}):
        subset = [r for r in rows if r[field] == name]
        for arm in ARMS:
            yield {
                "group": name,
                "arm": arm,
                "n": len(subset),
                "correct": sum(r[arm] == r["expected"] for r in subset),
                "false_keep": sum(r[arm] == "keep" != r["expected"] for r in subset),
                "lost_keep": sum(r[arm] != "keep" == r["expected"] for r in subset),
            }
