"""Candidate sets for a fictional network. Inputs are incomplete observations and reference sightings."""

import sys
from collections import Counter, defaultdict
from itertools import pairwise
from pathlib import Path

from agreement_extract import identity, parse, request
from clauses import csv_rows
from measure import save
from reader import load

FIELDS = ("minute", "place", "pattern", "color", "origin")


def shortest(roads):
    nodes = {p for a, b, _ in roads for p in (a, b)}
    dist = {(a, b): 0 if a == b else float("inf") for a in nodes for b in nodes}
    for a, b, cost in roads:
        if cost < 0:
            raise ValueError("negative travel")
        dist[a, b] = dist[b, a] = min(dist[a, b], cost)
    for k in nodes:
        for a in nodes:
            for b in nodes:
                dist[a, b] = min(dist[a, b], dist[a, k] + dist[k, b])
    return dist


def possible(obs, anchors, dist, cut, travel):
    """Use one common feasible observation minute per entity across all known anchors."""
    minute = int(obs["minute"])
    place = obs["place"]
    if travel and (minute < 0 or not place):
        return None
    tracks = defaultdict(list)
    for entity, tag, loc, at, received in anchors:
        if received <= cut:
            tracks[entity].append((tag, loc, at))
    result = []
    for entity, track in sorted(tracks.items()):
        if not all(
            x == "?" or x == y for x, y in zip(obs["pattern"], track[0][0], strict=True)
        ):
            continue
        times = range(max(0, minute - 1), min(int(obs["received"]), minute + 1) + 1)
        if not travel or any(
            all(dist[place, loc] <= abs(t - at) for _, loc, at in track) for t in times
        ):
            result.append(entity)
    return result


def decode(row, proposal, places):
    req = request(row, places)
    if identity(req) != proposal["request"] or row["id"] != proposal["id"]:
        raise ValueError("wrong request")
    data = parse(req, proposal["code"])
    if data is None:
        raise ValueError("invalid response")
    return {
        "id": row["id"],
        "received": row["received"],
        "minute": str(data["minute"]),
        "place": places.get(data["place"], ""),
        "pattern": "".join(data[f"p{i}"] for i in range(1, 6)),
        "color": data["color"],
        "origin": row["id"] if data["origin"] == "self" else data["origin"],
    }


def predict(rows, anchors, dist):
    def candidates(r, cut, travel):
        ids = possible(r, anchors, dist, cut, travel)
        return "unknown" if ids is None else " ".join(ids)

    final = max([int(x["received"]) for x in rows] + [a[-1] for a in anchors])
    result = []
    for r in rows:
        received = int(r["received"])
        result.append(
            r
            | {
                "tag": candidates(r, received, False),
                "arrival": candidates(r, received, True),
                "final": candidates(r, final, True),
            }
        )
    return sorted(
        result, key=lambda r: (int(r["minute"]) < 0, int(r["minute"]), r["id"])
    )


def validate(truth, anchors, dist):
    tracks = defaultdict(set)
    for entity, _, place, t, _ in anchors:
        tracks[entity].add((t, place))
    for r in truth.values():
        tracks[r["entity"]].add((int(r["truth_minute"]), r["place"]))
    for track in tracks.values():
        for (t, a), (u, b) in pairwise(sorted(track)):
            assert dist[a, b] <= u - t, (a, b, t, u)


def score(rows, truth, mode, arm):
    count = Counter()
    for r in rows:
        target = truth[r["id"]]
        if target["origin"] != r["id"]:
            continue
        ids = r[arm].split()
        count["n"] += 1
        if ids == ["unknown"]:
            count["unknown"] += 1
            continue
        hit = target["entity"] in ids
        count["lost"] += int(not hit)
        if len(ids) == 1:
            count["correct" if hit else "wrong"] += 1
        else:
            count["ambiguous" if ids else "conflict"] += 1
    return {
        "mode": mode,
        "arm": arm,
        **{
            k: count[k]
            for k in (
                "n",
                "correct",
                "wrong",
                "ambiguous",
                "conflict",
                "unknown",
                "lost",
            )
        },
    }


def trial(n, out):
    spec = load(n / "map.json")
    anchors = spec["anchors"]
    dist = shortest(spec["minimum_minutes_undirected"])
    rows = csv_rows(n / "reports.csv")
    proposals = csv_rows(out / "proposals.csv")
    luna = [decode(r, p, spec["places"]) for r, p in zip(rows, proposals, strict=True)]
    timeline = predict(luna, anchors, dist)
    save(out / "timeline.csv", timeline)
    truth = {r["id"]: r for r in csv_rows(n / "routes-key.csv")}
    validate(truth, anchors, dist)
    assert len(luna) == len(truth) == 20
    transcribed = [
        {k: truth[r["id"]][k] for k in FIELDS}
        | {"id": r["id"], "received": r["received"]}
        for r in rows
    ]
    control = predict(transcribed, anchors, dist)
    save(
        out / "extraction.csv",
        [
            {
                "field": k,
                "matches": sum(
                    a[k] == b[k] for a, b in zip(luna, transcribed, strict=True)
                ),
                "total": len(luna),
            }
            for k in FIELDS
        ],
    )
    save(
        out / "routes.csv",
        [
            score(view, truth, mode, arm)
            for mode, view in (("transcribed", control), ("luna", timeline))
            for arm in ("tag", "arrival", "final")
        ],
    )


if __name__ == "__main__":
    trial(*map(Path, sys.argv[1:]))
