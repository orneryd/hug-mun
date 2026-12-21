"""Paired rows across snapshots. A correct operation need not pass the host."""

import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median
from oracle import cases

arms = ("published", "router-8", "fused", "residual", "stock", "adapter", "oracle")
root = Path(sys.argv[1])
expected = list(cases())
assert Counter(n for n, *_ in expected) == {"typed": 128, "fresh": 24, "new": 48}
rows = {}
with (root / "paired.csv").open("w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(
        [
            "panel",
            "index",
            "expected",
            "arm",
            "masked_op",
            "first",
            "second",
            "exact_both",
        ]
    )
    for arm in arms:
        name = arm if arm in ("stock", "adapter", "oracle") else "op-" + arm
        labels = json.loads((root / f"{name}.json").read_text())
        lines = (root / f"post-{arm}.log").read_text().splitlines()
        tests = [line.split()[1:] for line in lines if line.startswith("case ")]
        assert len(tests) == 2 * len(expected)
        assert sum(" panel " in line for line in lines) == 6
        correct = Counter()
        predicted = Counter()
        ops = Counter()
        for j, (panel, i, op, raw, masked) in enumerate(expected):
            pair = tests[j :: len(expected)]
            for x in pair:
                assert x[:3] == [panel, str(i), op] and x[4] in ("true", "false")
            both = all(x[4] == "true" for x in pair)
            chosen = labels[masked][0]
            correct[panel] += both
            predicted[panel] += chosen == op
            if panel == "new":
                ops[op] += both
            rows[arm, panel, i] = both
            w.writerow([panel, i, op, arm, chosen, pair[0][3], pair[1][3], int(both)])
        print(arm, dict(correct), dict(ops), "masked", dict(predicted))
        if arm in ("stock", "adapter"):
            times = sorted(t for _, t in labels.values())
            assert len(times) == 304
            print("p50,p95 ns", median(times), times[288])
        for panel in ("fresh", "new"):
            diff = defaultdict(list)
            for n, i, *_ in expected:
                if panel == n and rows[arm, n, i] != rows["published", n, i]:
                    diff["won" if rows[arm, n, i] else "lost"].append(i)
            print(panel, dict(diff))

# Include timings for the two real inference passes, never Go lookup timings.
with (root / "decisions.csv").open("w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["position", "stock", "stock_ns", "adapter", "adapter_ns"])
    stock, adapter = [
        json.loads((root / f"{name}.json").read_text()) for name in ("stock", "adapter")
    ]
    order = json.loads((root / "inputs.json").read_text())
    assert list(stock) == list(adapter) == order
    for i, prompt in enumerate(order, 1):
        w.writerow([i, *stock[prompt], *adapter[prompt]])
