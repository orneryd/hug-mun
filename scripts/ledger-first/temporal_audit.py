"""Verify fixed examples, arm isolation, stored citations and context limits."""

import gzip
import json
import sys
from collections import Counter
from pathlib import Path

from clauses import LIMIT, NOTES, csv_rows
from measure import save, sha
from reader import digest, load
from temporal_packets import check


def measurements(lab, old):
    expected = {
        "0012f24b4d39": [("throughput", "tags/s", "150"), ("latency", "s", "0.1")],
        "0021dd5a12d5": [("throughput", "updates/s", "300")],
        "004556a5dbca": [],
        "0075e04d505e": [],
        "01200e175b1a": [],
        "014431c78d4b": [],
    }
    assert set(expected) == {
        r["source_prefix"]
        for r in csv_rows(NOTES / "measure-bindings" / "review.csv")
        if r["assessment"] == "error"
    }
    before = {
        r["scope"]: r for r in csv_rows(NOTES / "measure-bindings" / "stores.csv")
    }
    losses = Counter()
    after = []
    for r in csv_rows(lab / "stores.csv"):
        scope = r["scope"]
        oldrow = before.pop(scope)
        path = Path("stores") / (scope + ".json.gz")
        assert (
            sha(lab / path) == r["index_sha"] and sha(old / path) == oldrow["index_sha"]
        )
        prev = json.loads(gzip.decompress((old / path).read_bytes()))
        now = json.loads(gzip.decompress((lab / path).read_bytes()))
        assert now.keys() == prev.keys()
        for k, vs in prev.items():
            for (f, _, seen), (_, _, visible) in zip(vs, now[k], strict=True):
                if seen and f["first"] and not visible:
                    losses[f["metric"]] += 1
            token = digest([scope, k])[:12]
            if token not in expected:
                continue
            kept = [(f["metric"], f["unit"], f["value"]) for f, _, ok in now[k] if ok]
            assert kept == expected.pop(token)
            after.append(
                {
                    "source_prefix": token,
                    "admitted": len(kept),
                    "units": " ".join(f[1] for f in kept),
                }
            )
    assert not expected and not before
    save(lab / "regressions.csv", after)
    print("Lost dated hints", losses)


def validate(lab, arms):
    summary = []
    for arm in arms:
        folder = lab / arm
        packets = load(folder / "packets.json")
        hits = load(folder / "live-hits.json")
        panels = load(folder / "panel.json")
        rows = {r["name"]: r for r in csv_rows(folder / "trace.csv")}
        for panel in panels:
            k = panel["Scope"]
            default = load(lab / "rules" / (k + ".json"))
            roles = load(folder / (k + ".json"))
            for a, b in zip(default, roles, strict=True):
                assert a | {"role": b["role"]} == b and (a["review"] or a == b)
            links = check(panel, hits.pop(k))
            for i in (1, 2):
                name = f"{k}-{i}"
                packet = packets.pop(name)
                trace = rows.pop(name)
                assert digest(packet["evidence"]) == trace["packet"]
                assert links == int(trace["links"])
                assert (
                    len(packet["evidence"]) == int(trace["chars"]) <= LIMIT
                    and packet["union_chars"] <= LIMIT
                )
            summary.append(
                {
                    "arm": arm,
                    "key": k,
                    "dates": len(roles),
                    "pool": sum(r["review"] for r in roles),
                    "changed": sum(r["role"] != r["default"] for r in roles),
                    "nodes": len(panel["Nodes"]),
                    "links": links,
                    "roles_sha": digest(roles),
                }
            )
        assert not hits and not packets and not rows
        if arm != "rules":
            paths = list((folder / "cache").glob("*.json"))
            print(
                arm,
                len(paths),
                "unique",
                sum(not load(p)["valid"] for p in paths),
                "invalid",
            )
    save(lab / "classification.csv", summary)


if __name__ == "__main__":
    lab, old = map(Path, sys.argv[1:3])
    measurements(lab, old)
    validate(lab, sys.argv[3:])
