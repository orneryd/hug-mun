"""Separate a named landmark from a proximity relation in fictional reports."""

import re
from collections import defaultdict

from agreement_routes import shortest
from clauses import csv_rows
from event_precision import DIRECTION, NEAR, decide, evidence, verify
from measure import save
from neighbor_trial import proof
from reader import digest
from reconstruct_luna import inputs
from specialist_extract import fictional


def landmark(words, places):
    ws = [x.casefold() for x in words]
    found = set()
    for name, loc in places.items():
        parts = name.casefold().split()
        for i in range(len(ws) - len(parts) + 1):
            if ws[i : i + len(parts)] != parts:
                continue
            left = ws[:i]
            if left and left[-1] == "the":
                left = left[:-1]
            prep = left[-1] if left else ""
            if prep in DIRECTION or prep in {"maybe", "possibly", "perhaps", "not"}:
                continue
            if any(
                x in {"maybe", "perhaps", "possibly", "not", "toward", "towards"}
                for x in left[-3:]
            ):
                continue
            found.add((loc, 1 if prep in NEAR else 2))
    return found.pop() if len(found) == 1 else ("", 0)


def feasible(obs, anchors, dist, cut, sites, tol, checks):
    e = obs["e"]
    tracks = defaultdict(list)
    for v, tag, loc, at, received in anchors:
        if received <= cut:
            tracks[v].append((tag, loc, at))
    ids = []
    for v, track in sorted(tracks.items()):
        if not all(
            x == "?" or x == y for x, y in zip(obs["pattern"], track[0][0], strict=True)
        ):
            continue
        t = obs["minute"]
        rows = [
            [dist[p, loc] <= abs(m - at) for _, loc, at in track]
            for p in sorted(sites)
            for m in range(max(0, t - tol), min(t + tol, obs["received"]) + 1)
        ]
        checks.append([e, rows])
        if decide(e, rows)[3]:
            ids.append(int(v[1:]))
    if not (decide(e)[0] and e["timeLinked"] and e["siteLinked"]):
        return None
    return ids


def trial(s, notes, out, raw):
    reports, spec = fictional(notes / "temporal-agreement")
    anchors = spec["anchors"]
    roads = spec["minimum_minutes_undirected"]
    dist = shortest(roads)
    graph = defaultdict(set)
    for x, y, _ in roads:
        graph[x].add(y)
        graph[y].add(x)
    last = max([a[-1] for a in anchors] + [int(r["received"]) for r in reports])
    clocks = {
        r["id"]: int(r["minute"])
        for r in csv_rows(
            s / "temporal-specialists-v1/police/full/output/checked-timeline.csv"
        )
    }
    controls = {
        (r["report"], r["cut"], r["arm"]): r for r in csv_rows(out / "sightings.csv")
    }
    ws = {key[1]: w for key, w in inputs_until_beam(s, notes)}
    checks = []
    assignments = []
    results = []
    for r in reports:
        rid = r["id"]
        words = ws[rid]
        local = raw["fiction", digest(words)]
        text = r["text"].casefold()
        direct = not local["relay"] and not re.search(
            r"\b(?:relaying|repeating|did not see|they said|might have seen|may have seen)\b",
            text,
        )
        site, level = landmark(words, spec["places"])
        minute = clocks[rid]
        approx = bool(
            re.search(
                r"\b(?:around|about|roughly|approximately)\s+(?:\d|one|two|three)", text
            )
        )
        time = 0 if minute < 0 else 1 if approx else 2
        received = int(r["received"])
        for label, cut in [("arrival", received), ("final", last)]:
            for arm in ("explicit", "point", "near", "range", "unbounded", "augmented"):
                prior = controls[
                    rid, label, "supplement" if arm == "augmented" else "fresh"
                ]
                p, precision = site, level
                if arm == "augmented" and not p:
                    p = prior["place"]
                    precision = 2 if p else 0
                if arm == "explicit" and precision == 1:
                    p, precision = "", 0
                sites = {p} if p else set()
                if precision == 1 and arm != "point":
                    sites.update(graph if arm == "unbounded" else graph[p])
                tol = (
                    2 if time == 1 and arm in {"range", "unbounded", "augmented"} else 1
                )
                e = evidence(direct, True, time, precision, minute >= 0)
                obs = {
                    "e": e,
                    "pattern": prior["pattern"],
                    "received": received,
                    "minute": minute,
                }
                ids = feasible(obs, anchors, dist, cut, sites, tol, checks)
                reason = (
                    "unknown"
                    if ids is None
                    else "conflict"
                    if not ids
                    else "ambiguous"
                    if len(ids) > 1
                    else "accepted"
                )
                answer = ids[0] if reason == "accepted" else 0
                assignments.append([ids is None, ids or []])
                results.append(
                    {
                        "report": rid,
                        "cut": label,
                        "arm": arm,
                        "direct": int(direct),
                        "time": time,
                        "site": p,
                        "precision": precision,
                        "sites": len(sites),
                        "tolerance": tol,
                        "options": " ".join(map(str, ids or [])),
                        "reason": reason,
                        "answer": answer,
                    }
                )
    assert len(results) == 240 and proof("ReportChoice", assignments) == [
        r["answer"] for r in results
    ]
    verify(checks)
    save(out / "routes.csv", results)


def inputs_until_beam(s, notes):
    for key, w in inputs(s, notes):
        if key[0] == "beam":
            break
        if key[0] == "fiction":
            yield key, w
