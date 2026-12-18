"""Replay all claim supports, including premises without any matching report."""

import sys
from pathlib import Path

from clauses import csv_rows
from measure import save, sha
from neighbor_trial import proof
from premise_ingest import decide, evidence
from reader import load


def verify(rows):
    batch = []
    expected = []
    for p, xs in rows:
        d = decide(p, xs)
        batch.append(
            {
                "p": {"tail": "", "guarded": False, **p},
                "xs": [{"tail": "", "guarded": False, **x} for x in xs],
            }
        )
        expected.append([[evidence(p, x) for x in xs], [d["conflict"], d["level"]]])
    actual = proof("Premise", batch)
    assert actual == expected, next(
        ((u, v) for u, v in zip(actual, expected) if u != v), len(actual)
    )


def run(lab):
    checks = []
    trace = []
    for r in csv_rows(lab / "inventory.csv"):
        path = lab / "claims" / (r["scope"] + ".json")
        assert sha(path) == r["claims_sha"]
        rows = load(path)
        for p in rows:
            if p["kind"] != "premise":
                continue
            xs = [rows[i] for i in p["candidates"]]
            result = decide(p, xs)
            assert all(p[k] == v for k, v in result.items())
            checks.append((p, xs))
            if p["candidates"]:
                trace.append(
                    {
                        "scope": p["scope"],
                        "id": p["id"],
                        "turn": p["turn"],
                        "lo": p["lo"],
                        "hi": p["hi"],
                        "candidates": len(xs),
                        "eligible": int(p["safe"]),
                        "conflict": int(p["conflict"]),
                        "level": p["level"],
                        "witnesses": " ".join(str(rows[i]["turn"]) for i in p["links"]),
                    }
                )
    print(len(checks), sum(len(xs) for _, xs in checks), flush=True)
    for i in range(0, len(checks), 1500):
        verify(checks[i : i + 1500])
    save(lab / "links.csv", trace)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
