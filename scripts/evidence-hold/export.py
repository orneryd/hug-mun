"""Aggregate the model and storage audit without sharing any user text."""

import json
import sys
from pathlib import Path

from measure import save


def export(out):
    def data(path):
        return [json.loads(line) for line in (out / path).read_text().splitlines()]

    rows = data("results.jsonl")
    totals = {
        k: sum(r[k] for r in rows)
        for k in ("reports", "first", "repeat", "cardinality", "overlap")
    }
    votes = data("votes.jsonl")
    fiction = data("fiction/votes.jsonl")
    assert len(votes) == totals["cardinality"] + totals["overlap"]
    assert len(fiction) == 52
    save(
        out / "admission.csv",
        [
            {
                **totals,
                "beam_reviews": len(votes),
                "beam_yes": sum(r["vote"] == "Y" for r in votes),
                "fiction_stress_reviews": len(fiction),
                "fiction_yes": sum(r["vote"] == "Y" for r in fiction),
            }
        ],
    )


if __name__ == "__main__":
    export(Path(sys.argv[1]))
