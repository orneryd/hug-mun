"""Score reconstructed addresses only after checking the encoded layouts."""

import sys
from pathlib import Path

from clauses import csv_rows
from score_space import grade

from repeat import MODES, unpack
from score_bridge import compare, coverage


def run(s, notes, base, out):
    costs = {r["name"]: r for r in csv_rows(out / "paths.csv")}
    assert len(costs) == 2000
    grade(
        s,
        notes,
        base,
        out,
        "report-bridge/repeat",
        ("linked", "source", *MODES),
        {"linked": "linked", "source": "append"},
        "action-index",
        ("used", "references", "saved"),
        report=compare,
        unpack_view=unpack,
    )
    coverage(out, MODES)
    assert all(int(r["lost_support"]) == 0 for r in csv_rows(out / "allocation.csv"))
    # The content decoder records [charged size, addresses] for every packet.
    import json

    records = 0
    with (out / "decoded.jsonl").open() as f:
        for line, evidence in zip(f, csv_rows(out / "evidence.csv"), strict=True):
            n, _ = json.loads(line)
            m = evidence["method"]
            if m in MODES:
                assert n == int(costs[evidence["name"]][m + "_chars"]) <= 32000
                records += 1
    assert records == 6000


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
