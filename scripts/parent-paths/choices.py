"""Read only evaluated checkpoints. A missing checkpoint never implies no event."""

import json
import sys
from pathlib import Path

from measure import save

from joint import collapse


def read(rows, left, right, cut):
    if left == right:
        raise ValueError("need two distinct reports")
    result = {"left": left, "right": right, "as_of": cut, "decision": None}
    candidates = [
        r for r in rows if {left, right} == {r["a"], r["b"]} and r["cut"] == cut
    ]
    if not candidates:
        return dict(**result, status="not_evaluated", choices=[], relations=[])
    assert all(r["joint"] == candidates[0]["joint"] for r in candidates)
    r = candidates[0]
    pairs = [(a, b) if r["a"] == left else (b, a) for a, b in r["joint"]]
    alternatives = sorted(collapse(pairs))
    return dict(
        **result,
        status="conflict"
        if not pairs
        else "conditional"
        if len(alternatives) == 1
        else "ambiguous",
        choices=pairs,
        relations=[
            {
                "same_vehicle": v,
                "order": {-1: "before", 0: "same_minute", 1: "after"}[t],
            }
            for v, t in alternatives
        ],
    )


def run(out):
    rows = json.loads((out / "joint.json").read_text())
    changes = []
    for r in rows:
        a, b, t = r["a"], r["b"], r["cut"]
        f = read(rows, a, b, t)
        rev = read(rows, b, a, t)
        assert rev["choices"] == [(y, x) for x, y in f["choices"]]
        assert f["decision"] is rev["decision"] is None
        if collapse(r["joint"]) != collapse(r["independent"]):
            changes.append(
                dict(
                    a=a,
                    b=b,
                    cut=t,
                    choices=len(f["choices"]),
                    status=f["status"],
                    **f["relations"][0],
                )
            )
            assert len(f["relations"]) == 1
    save(out / "changed.csv", changes)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
