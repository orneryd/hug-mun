"""Verify cross-stage controls and the additional page accounting on frozen traces."""

import json
import sys
from pathlib import Path

from verify_controls import check, table


def audit(prior, first, next_page, pool):
    check(prior, first)
    files = sorted((first / "results").glob("*.json"))
    assert len(files) == 100
    for f in files:
        stages = [
            json.loads((root / "results" / f.name).read_text())
            for root in (first, next_page, pool)
        ]
        for a, b, c in zip(*stages, strict=True):
            for cap, p in a.items():
                protected = p["protected"]
                assert b[cap]["protected"] == protected == c[cap]["protected"]
                assert b[cap]["full"] == c[cap]["full"]
                for packet in (b[cap], c[cap]):
                    for mode, t in packet.items():
                        n = len(protected["opened"])
                        assert t["opened"][:n] == protected["opened"]
                        assert set(t["opened"]).isdisjoint(k for k, _, _ in t["spans"])
                        if mode == "spare":
                            assert t["bytes"] <= int(cap)
                        else:
                            assert 0 <= t["bytes"] - protected["bytes"] <= 32000
    for root in (first, next_page, pool):
        rows = table(root, "metrics.csv")
        compare = lambda v, rows=rows: [
            {k: x for k, x in row.items() if k != "version"}
            for row in rows
            if row["version"] == v
        ]
        assert compare("original") == compare("corrected")
    observations = json.loads((pool / "incidents.json").read_text())
    baseline = {
        (r["stage"], r["cap"], r["source"]): r
        for r in observations
        if r["arm"] == "protected"
    }
    assert len(baseline) == 108
    for r in observations:
        old = baseline[r["stage"], r["cap"], r["source"]]
        assert all(r["links"][k] == v for k, v in old["links"].items())
        assert 0 <= r["bytes"] - old["bytes"] <= 512
        assert r["decision"] is None
    print("Both rubrics, full prefixes and per-page caps agree.")


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
