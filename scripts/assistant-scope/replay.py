"""Repeat the frozen host reads and check case-level parity without refitting."""

import sys, os, shutil, json, csv
from pathlib import Path
from trial import ARMS, grade, run

out = Path(sys.argv[1]).resolve()
os.environ["NORNICDB_EXPERIMENTAL_GUIDED_TRAVERSAL_ENABLED"] = "true"
gold = (out / "paired.csv").read_bytes()
for base in ARMS:
    for arm in (base, base + "-scope"):
        log = out / f"post-{arm}.log"
        shutil.copy(log, log.with_suffix(".original"))
        run.run(out, arm, True)
grade(out, True, ARMS)
assert (out / "paired.csv").read_bytes() == gold
# Cross-check masked native predictions and keep measured Qwen latencies.
with (out / "decisions.csv").open("w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    order = json.loads((out / "inputs.json").read_text())
    names = ARMS[:5]
    native = {
        name: [
            json.loads(line)
            for line in (out / (name + ".jsonl")).read_text().splitlines()
        ]
        for name in names
    }
    qwen = [json.loads((out / (name + ".json")).read_text()) for name in ARMS[5:8]]
    w.writerow(
        [
            "position",
            *names,
            "stock",
            "stock_ns",
            "adapter",
            "adapter_ns",
            "matched",
            "matched_ns",
        ]
    )
    for i, text in enumerate(order):
        assert all(native[name][i]["Text"] == text for name in names)
        w.writerow(
            [
                i + 1,
                *[native[name][i]["Choice"] for name in names],
                *[item for data in qwen for item in data[text]],
            ]
        )
