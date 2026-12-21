"""Recalculate medians and enforce schedule equivalence from the public observations."""

import json, sys
from pathlib import Path
from statistics import median


def summarize(root):
    fixed = json.loads((root / "timing.json").read_text())
    reference = fixed["rows"][0]["tokens"]
    for name, n in [("timing", 16), ("natural", 8)]:
        trace = json.loads((root / (name + ".json")).read_text())
        assert trace["prompt"] == fixed["prompt"]
        assert reference[8] == 106 and 106 not in reference[:8]
        assert len(trace["rows"]) == 32 and len(trace["split"]) == 6
        for r in trace["rows"] + trace["split"]:
            assert r["tokens"] == reference[: n + 1]
            assert len(r["checks"]) == (n // r["period"] if r["period"] else 0)
            assert sum(c[0] for c in r["checks"]) < r["ns"]
            for trip, action, db in r["checks"]:
                assert trip >= action >= sum(db) > 0 and min(db[:4]) > 0 and db[4] == 0
        for p in [0, n, 4, 1]:
            rows = [r for r in trace["rows"] if r["period"] == p]
            assert len(rows) == 8
            d = [r["ns"] / 1e6 for r in rows]
            print(
                name,
                p,
                "ms median/min/max",
                median(d),
                min(d),
                max(d),
                "steps/s",
                n * 1000 / median(d),
                "with prefill ms",
                median((r["ns"] + r["prefill"]) / 1e6 for r in rows),
            )
        print("prefill ms", median(r["prefill"] for r in trace["rows"]) / 1e6)
        print(
            "round trip/action/DB ms",
            [
                median(c) / 1e6
                for c in zip(
                    *[
                        (trip, action, sum(db))
                        for r in trace["rows"]
                        for trip, action, db in r["checks"]
                    ]
                )
            ],
        )
        print(
            "body/head ms",
            [
                median(c) / 1e6
                for c in zip(*(s for r in trace["split"] for s in r["stages"]))
            ],
        )
    rows = json.loads((root / "adapter-time.json").read_text())
    assert all(r["tokens"] == reference for r in rows if r["on"])
    for on in [True, False]:
        d = [r["ns"] / 16e6 for r in rows if r["on"] == on]
        assert len(d) == 8
        print("adapter", on, "ms per step median/min/max", median(d), min(d), max(d))


if __name__ == "__main__":
    summarize(Path(sys.argv[1]))
