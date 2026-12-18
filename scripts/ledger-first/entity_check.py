"""Independently reconstruct every source path and check each returned walk in Lean."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from dual_graph import gate
from measure import save, sha
from reader import digest, load

CHANNELS = ("Hybrid", "Lexical", "Dense")


def points(data):
    groups = defaultdict(lambda: defaultdict(list))
    observations = {}
    for m in data["messages"]:
        for e in m["events"]:
            pos = f"e{m['turn']}.{e['offset']}"
            assert pos not in observations
            p = {
                "scope": data["scope"],
                "topic": e["occurred"],
                "field": "report",
                "id": pos,
                "turn": m["turn"],
                "offset": e["offset"],
                "day": 0,
                "current": False,
            }
            groups[p["topic"]]["report"].append(p)
            observations[pos] = p
    assert set(groups) == {n["id"] for n in data["entities"]}
    retired = {r["revises"] for r in data["reports"]}
    for r in data["reports"]:
        if r["id"] in retired:
            continue
        p = observations[r["source"]]
        assert r["subject"] == p["topic"] and p["turn"] == r["recorded"]
        groups[p["topic"]][r["field"]].append(
            p | {"field": r["field"], "day": r["since"], "current": True}
        )
    for fields in groups.values():
        for path in fields.values():
            path.sort(key=lambda p: (p["day"], p["turn"], p["offset"]), reverse=True)
    return groups


def channels(row):
    hybrid = []
    for topic, score, method, vector, lexical, fallback in row["Hybrid"]:
        assert (
            method == "rrf_hybrid" and fallback is False and (vector > 0 or lexical > 0)
        )
        assert score == sum(1 / (60 + i) for i in (vector, lexical) if i > 0)
        hybrid.append(topic)
    return {
        "Hybrid": hybrid,
        "Lexical": row["Lexical"] or [],
        "Dense": row["Dense"] or [],
    }


def verify(work, out):
    folder = work / "verified"
    folder.mkdir(exist_ok=True)
    tables = []
    binary = sha(work / "probe")
    with gate("entity") as check:
        for path in sorted((work / "inputs").glob("*.json")):
            data = load(path)
            scope = data["scope"]
            reply = load(work / "ranked" / path.name)
            assert scope == path.stem and reply["sig"] == [sha(path), binary]
            groups = points(data)
            known = data["messages"][-1]["turn"]
            counts = Counter()
            verified = []
            assert len(reply["rows"]) == 20
            for row in reply["rows"]:
                rankings = channels(row)
                assert set(row["Paths"]) == set().union(*rankings.values())
                tasks = []
                for channel, ids in rankings.items():
                    assert len(ids) == len(set(ids)) <= 24
                    counts[channel] += len(ids)
                    for rank, topic in enumerate(ids, 1):
                        paths = row["Paths"][topic]
                        assert paths.keys() == groups[topic].keys()
                        for field, ids2 in paths.items():
                            expected = groups[topic][field][:4]
                            assert ids2 == [x["id"] for x in expected]
                            tasks.append(
                                {
                                    "scope": scope,
                                    "topic": topic,
                                    "field": field,
                                    "rank": rank,
                                    "known": known,
                                    "head": expected[0]["id"],
                                    "path": expected,
                                }
                            )
                            counts["report" if field == "report" else "dated"] += 1
                assert tasks and all(check(tasks))
                counts["both"] += sum(x[3] > 0 and x[4] > 0 for x in row["Hybrid"])
                verified.append(rankings | {"paths": row["Paths"]})
            tables.append(
                dict(
                    scope=scope,
                    entities=len(groups),
                    claims=len(data["reports"]),
                    **{k: counts[k] for k in (*CHANNELS, "both", "report", "dated")},
                    source=reply["sig"][0],
                    results=digest(verified),
                )
            )
            (folder / path.name).write_text(json.dumps(verified))
            print(scope, flush=True)
    assert len(tables) == 100
    save(out / "stores.csv", tables)


if __name__ == "__main__":
    verify(*map(Path, sys.argv[1:]))
