"""Pass only the questions to the embedded generator. Grade exact row sets."""

import json
import subprocess
import sys
from collections import Counter
from pathlib import Path


def run(root):
    here = Path(__file__).resolve().parent
    queries = json.loads((here / "queries.json").read_text())
    events = json.loads((here / "events.json").read_text())

    def lookup(k):
        e = events[int(k[1:]) - 1]
        return [e[c] for c in ["actor", "action", "object", "day", "place"]] + [
            "source-" + k
        ]

    with (root / "raw-demo.jsonl").open("w") as f:
        subprocess.run(
            [
                str(root / "demo"),
                str(root / "model.hm"),
                str(here / "events.json"),
                *(q for q, _ in queries),
            ],
            stdout=f,
            check=True,
        )
    observed = [
        json.loads(row) for row in (root / "raw-demo.jsonl").read_text().splitlines()
    ]
    assert len(observed) == 4 * len(queries)
    counts = Counter()
    for j, r in enumerate(observed):
        q, ids = queries[j // 4]
        assert (
            r["question"] == q
            and r["arm"] == ["plain", "search", "initial", "trained"][j % 4]
        )
        assert r["columns"] == ["actor", "action", "object", "day", "place", "source"]
        ref = [lookup(k) for k in ids]
        assert r["rows"] == ref or r["rows"] == []
        counts[
            r["arm"], "returned" if r["rows"] else "miss" if ref else "withheld"
        ] += 1
    print(counts)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
