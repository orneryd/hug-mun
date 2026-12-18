"""Post hoc: can the new policy reject the previous numeric counterexamples?"""

import sys
from pathlib import Path

from clauses import NOTES, csv_rows
from measure import save, sha
from promotion import pairs, stream
from reader import digest, load


def trace(work, root, prior, out):
    original = (work / "previous" / "previous" / "previous").resolve()
    old = {r["pair"]: r["cue"] for r in csv_rows(NOTES / "promotion" / "review.csv")}
    claims = {r["id"]: r for r in csv_rows(out / "claims.csv")}
    datasets = {r["key"]: r for r in csv_rows(NOTES / "ledger-query" / "datasets.csv")}
    seals = {r["scope"]: r for r in csv_rows(NOTES / "entity-first" / "stores.csv")}
    rows = []
    for scope in sorted({r["scope"] for r in claims.values()}):
        file = original / "inputs" / (scope + ".json")
        assert sha(file) == seals[scope]["source"]
        events = stream(load(file), root, prior, datasets[scope])
        for (x, _), (y, _) in pairs(events):
            h = digest([scope, x["source"], y["source"]])
            if h not in old:
                continue
            a = claims[digest([scope, x["source"]])]
            b = claims[digest([scope, y["source"]])]
            rows.append(
                {
                    "pair": h,
                    "cue": old.pop(h),
                    "earlier": a["raw"],
                    "later": b["raw"],
                    "both_exact_before_gate": a["raw"] == b["raw"] == "E",
                    "both_exact_after_gate": a["role"] == b["role"] == "E",
                }
            )
    assert not old and len(rows) == 29
    save(out / "previous-pairs.csv", rows)


if __name__ == "__main__":
    trace(*map(Path, sys.argv[1:]))
