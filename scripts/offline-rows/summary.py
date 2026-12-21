"""Save outcomes on synthetic records without duplicating their text."""

import csv
import json
import sys
from pathlib import Path


def summarize(out):
    with (out / "rows.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            ["presentation", "question", "arm", "decision", "selection", "sources"]
        )
        for side, path in (("ranked", out), ("reversed", out / "reversed")):
            rows = (path / "raw-demo.jsonl").read_text().splitlines()
            assert len(rows) == 56
            for j, s in enumerate(rows):
                r = json.loads(s)
                w.writerow(
                    [
                        side,
                        1 + j // 4,
                        r["arm"],
                        r["meta"]["decision"],
                        r["meta"].get("selected", ""),
                        " ".join(x[-1] for x in r["rows"]),
                    ]
                )


if __name__ == "__main__":
    summarize(Path(sys.argv[1]))
