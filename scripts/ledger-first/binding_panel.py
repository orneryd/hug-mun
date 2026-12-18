"""Prepare masked report chains, then independently check each snapshot touch."""

import gzip
import json
import sys
from collections import Counter
from pathlib import Path

from clauses import csv_rows
from measure import save, sha
from reader import load


def prepare(lab, out):
    packets = load(lab / "packets.json")
    panels = []
    for row in csv_rows(out / "stores.csv"):
        s = row["scope"]
        path = lab / "stores" / (s + ".json.gz")
        assert sha(path) == row["index_sha"]
        store = json.loads(gzip.decompress(path.read_bytes()))
        slots = {}
        for group in store.values():
            for f, _, ok in group:
                if ok:
                    slots.setdefault((f["report"], f["metric"], f["unit"]), f)
        cases = packets[s]
        seeds = []
        for i in sorted(cases, key=int):
            assert cases[i]["matched"]["A"] == cases[i]["ceiling"]["A"]
            seeds.append(cases[i]["matched"]["A"])
        panels.append(
            {"Scope": s, "Nodes": [slots[k] for k in sorted(slots)], "Questions": seeds}
        )
    (lab / "panel.json").write_text(json.dumps(panels, separators=(",", ":")))


def candidates(hits, seeds):
    remaining = {}
    for hit in hits:
        source = hit["Source"]
        if source not in seeds:
            remaining[source] = max(remaining.get(source, 0), int(hit["Promoted"]))
    return remaining


def audit(lab, out):
    hits = load(lab / "live-hits.json")
    packets = load(lab / "packets.json")
    results = []
    ranks = {}
    for p in load(lab / "panel.json"):
        s = p["Scope"]
        last = {}
        links = []
        for f in p["Nodes"]:
            key = f["metric"], f["unit"]
            if key in last:
                a = last[key]
                assert a["report"] < f["report"]
                links.append((a["source"], f["source"], key))
            last[key] = f
        counts = Counter()
        ranks[s] = {}
        for i, seeds, actual in zip(
            sorted(packets[s], key=int), p["Questions"], hits.pop(s), strict=True
        ):
            assert seeds == packets[s][i]["matched"]["A"]
            expected = []
            for a, b, slot in links:
                if a in seeds:
                    counts[b, slot] += 1
                    n = counts[b, slot]
                    expected.append((b, n, n >= 3))
            assert sorted(expected) == sorted(
                (x["Source"], x["Reads"], x["Promoted"]) for x in actual
            )
            ranks[s][i] = candidates(actual, seeds)
            assert set(ranks[s][i]) == {source for source, _, _ in expected} - set(
                seeds
            )
            results.append(
                {
                    "scope": s,
                    "index": i,
                    "nodes": len(p["Nodes"]),
                    "links": len(links),
                    "hits": len(actual),
                    "hot": sum(x["Promoted"] for x in actual),
                    "new": len(ranks[s][i]),
                    "new_hot": sum(ranks[s][i].values()),
                }
            )
    assert not hits and len(results) == 400
    save(out / "access.csv", results)
    (lab / "ranks.json").write_text(json.dumps(ranks))


if __name__ == "__main__":
    {"prepare": prepare, "audit": audit}[sys.argv[1]](*map(Path, sys.argv[2:]))
