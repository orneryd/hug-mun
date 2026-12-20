"""Recompute every peer at the target's information cutoff. No recursive votes."""

import re
from collections import defaultdict

from agreement_routes import shortest
from clauses import csv_rows
from event_precision import evidence, verify
from measure import save
from neighbor_trial import proof
from origin_intersection import intersect, report
from precision_routes import feasible
from specialist_extract import fictional

POLICIES = ("prior", "overlap", "detail", "color")


def describe(text):
    t = text.casefold()
    colors = set(
        re.findall(
            r"\b(?:blue|green|red|white|black|gray|grey|yellow|silver|orange)\b", t
        )
    )
    moving = bool(
        re.search(r"\b(?:weav\w*|drift\w*|crossed the line|went over the line)\b", t)
        and not re.search(
            r"\b(?:unsure|unclear|not|never|maybe|possibly|might|which)\b", t
        )
    )
    return colors if len(colors) == 1 else set(), moving


def linked(a, b, arm):
    if (
        arm == "prior"
        or a["site"] != b["site"]
        or max(a["lo"], b["lo"]) > min(a["hi"], b["hi"])
    ):
        return False
    if arm == "overlap":
        return True
    symbols = [
        (x, y)
        for x, y in zip(a["pattern"], b["pattern"], strict=True)
        if "?" not in (x, y)
    ]
    if any(x != y for x, y in symbols):
        return False
    if arm == "color" and a["colors"] and b["colors"] and a["colors"] != b["colors"]:
        return False
    return len(symbols) >= 2 or (a["moving"] and b["moving"])


def routes(s, notes, out, tests, *, extra=None):
    reports, spec = fictional(notes / "temporal-agreement")
    roads = spec["minimum_minutes_undirected"]
    dist = shortest(roads)
    neighbors = defaultdict(set)
    for a, b, _ in roads:
        neighbors[a].add(b)
        neighbors[b].add(a)
    anchors = spec["anchors"]
    last = max([r[-1] for r in anchors] + [int(r["received"]) for r in reports])
    sites = {
        (r["report"], r["cut"]): r
        for r in csv_rows(out / "routes.csv")
        if r["arm"] == "range"
    }
    patterns = {
        (r["report"], r["cut"]): r["pattern"]
        for r in csv_rows(out / "sightings.csv")
        if r["arm"] == "fresh"
    }
    clocks = {
        r["id"]: int(r["minute"])
        for r in csv_rows(
            s / "temporal-specialists-v1/police/full/output/checked-timeline.csv"
        )
    }
    origins = {v: i for i, v in enumerate(sorted({r["source"] for r in reports}), 1)}
    offsets = defaultdict(list)
    for r in csv_rows(notes / "temporal-precision/results/offsets.csv"):
        if r["arm"] == "wide":
            offsets[r["report"], r["cut"]].append(r)
    results = []
    checks = []
    decisions = []

    def packet(r, label, cut, variant):
        key = r["id"], label
        p = sites[key]
        site = variant["site"] if variant else p["site"]
        t = int(variant["minute"]) if variant else clocks[r["id"]]
        vicinity = variant.get("field", "site") == "site" and p["precision"] == "1"
        tol = 2 if variant.get("field", "clock") == "clock" and p["time"] == "1" else 1
        places = ({site} | neighbors[site]) if vicinity else {site}
        received = int(r["received"])
        pattern = patterns[key]
        e = evidence(
            bool(int(p["direct"])), True, int(p["time"]), int(p["precision"]), t >= 0
        )
        candidates = feasible(
            {"e": e, "minute": t, "received": received, "pattern": pattern},
            anchors,
            dist,
            cut,
            places,
            tol,
            checks,
        )
        colors, moving = describe(r["text"])
        return {
            "ids": candidates,
            "lo": max(0, t - tol),
            "hi": min(received, t + tol),
            "site": site,
            "origin": origins[r["source"]],
            "pattern": pattern,
            "colors": colors,
            "moving": moving,
            "text": r["text"].casefold(),
        }

    for target in reports:
        rid = target["id"]
        for label, cut in [("arrival", int(target["received"])), ("final", last)]:
            # Arrival anchors and final anchors in this fixture have separate receipt windows.
            peers = [
                (r["id"], packet(r, label, cut, {}))
                for r in reports
                if r["id"] != rid and int(r["received"]) <= cut
            ]
            for variant in [{}] + offsets[rid, label]:
                a = packet(target, label, cut, variant)
                ref = variant or sites[rid, label]
                assert (a["ids"] or []) == list(map(int, ref["options"].split()))
                base = report(a["origin"], a["ids"] or [], direct=a["ids"] is not None)
                for arm in POLICIES if extra is None else ("distinct",):
                    registry = {v: tag for v, tag, _, _, at in anchors if at <= cut}
                    obs = [
                        report(
                            b["origin"],
                            b["ids"] or [],
                            direct=b["ids"] is not None,
                            linked=linked(a, b, arm)
                            if extra is None
                            else extra(a, b, registry),
                            different=a["text"] != b["text"],
                        )
                        for _, b in peers
                    ]
                    tests.append([base, obs])
                    flags, ids = intersect(base, obs)
                    used = " ".join(
                        k for (k, _), ok in zip(peers, flags, strict=True) if ok
                    )
                    missing = a["ids"] is None
                    decisions.append([missing, ids])
                    results.append(
                        {
                            "report": rid,
                            "cut": label,
                            "view": variant.get("field", "original"),
                            "site": a["site"],
                            "minute": variant.get("minute", clocks[rid]),
                            "arm": arm,
                            "peers": used,
                            "options": " ".join(map(str, ids)),
                            "reason": "unknown"
                            if missing
                            else "conflict"
                            if not ids
                            else "ambiguous"
                            if len(ids) > 1
                            else "accepted",
                            "answer": ids[0] if len(ids) == 1 else 0,
                        }
                    )
    verify(checks)
    assert len(results) == (312 if extra is None else 78) and proof(
        "ReportChoice", decisions
    ) == [r["answer"] for r in results]
    save(out / ("intersections.csv" if extra is None else "distinct.csv"), results)
