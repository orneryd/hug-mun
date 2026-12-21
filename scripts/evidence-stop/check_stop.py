"""Check replay, protected and one-read controls, and intervals of later evidence."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from measure import save
from verify_controls import table

from stop_pages import MODES, read
from stop_read import DEPTH


def check(out, controls):
    earlier = {
        (r["cap"], r["arm"], r["version"], r["metric"]): r
        for r in table(controls, "metrics.csv")
    }
    for row in table(out, "metrics.csv"):
        if row["arm"] in ("protected", "prior"):
            arm = "protected" if row["arm"] == "protected" else "any_cost"
            expected = earlier[row["cap"], arm, row["version"], row["metric"]]
            for key in ("n", "targets", "found", "complete"):
                assert row[key] == expected[key]
    st = {
        (r["stage"], r["cap"]): r
        for r in table(controls, "incidents.csv")
        if r["arm"] == "cost"
    }
    for row in table(out, "incidents.csv"):
        if row["arm"] == "one":
            assert {**row, "arm": "cost"} == st[row["stage"], row["cap"]]
    changes = defaultdict(Counter)
    paths = sorted((out / "traces").glob("*.json"))
    assert len(paths) == 100
    for path in paths:
        sealed = json.loads((out / "results" / path.name).read_text())
        for packet, graded in zip(json.loads(path.read_text()), sealed, strict=True):
            for cap, trace in packet.items():
                for name in MODES:
                    p, j, _ = read(trace, name)
                    assert p == graded[cap][name]
                    if j is None or j == DEPTH:
                        continue
                    chain = trace[MODES[name][0]]
                    changes[cap, name].update(
                        early=1,
                        later_warning=int(
                            not chain[j]["status"]["flagged"]
                            and chain[-1]["status"]["flagged"]
                        ),
                        revoked=int(not chain[-1]["status"][MODES[name][2]]),
                    )
    save(
        out / "later.csv",
        [dict(cap=cap, mode=name, **v) for (cap, name), v in changes.items()],
    )


if __name__ == "__main__":
    check(*map(Path, sys.argv[1:]))
