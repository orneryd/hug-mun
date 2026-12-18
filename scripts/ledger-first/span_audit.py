"""Validate cached grades and release only non-text diagnostics."""

import sys
from collections import Counter
from pathlib import Path

from clauses import csv_rows
from epoch_audit import paired
from measure import save, sha
from reader import load
from span_trial import challenges, evaluate
from temporal_evaluate import SCOPES


def audit(lab, prior, base, overlay, notes):
    for file in ("grades.csv", "coverage.csv"):
        old = {(r["arm"], r["name"]): r for r in csv_rows(prior / file)}
        new = {(r["arm"], r["name"]): r for r in csv_rows(lab / file)}
        assert all(new[k] == v for k, v in old.items())
    # Reuse the two-arm paired verifier without changing the three-arm run.
    folder = lab / "paired"
    folder.mkdir(exist_ok=True)
    for name in ("axes", "spans", "answers", "grades", "decisions.csv"):
        if not (folder / name).exists():
            (folder / name).symlink_to("../" + name)
    for name in ("grades.csv", "coverage.csv"):
        save(folder / name, [r for r in csv_rows(lab / name) if r["arm"] != "epoch"])
    paired(folder, prior, base, overlay, arms=("axes", "spans"))
    trace = list(csv_rows(lab / "decisions.csv"))
    for items in (trace, [r for r in trace if r["name"].rsplit("-", 1)[0] in SCOPES]):
        print(
            "hints",
            len(items),
            sum(int(r["changed"]) for r in items),
            sum(int(r["shown"]) for r in items),
        )
    rows = []
    old = list(csv_rows(prior / "ingestion.csv"))
    expected = {
        r["group"]: r["stop"]
        for r in csv_rows(notes.parent / "temporal-axes/expected.csv")
    }
    for arm, path in [("copy", lab), ("select", lab / "select")]:
        claims = load(path / "claims.json")
        outcomes = load(path / "grounded-cypher.json")
        assert (
            outcomes == load(path / "grounded-lean.json") == list(map(evaluate, claims))
        )
        assert len(outcomes) == 158
        for (label, _, want), (_, end) in zip(
            challenges(), outcomes[139:], strict=True
        ):
            assert bool(end) == want, label
        data = list(csv_rows(path / "extraction.csv"))
        counts = Counter()
        for r, b in zip(data, old, strict=True):
            assert all(
                r[k] == b[k] for k in ("scope", "group", "turn", "previous", "input")
            )
            g = r["group"]
            if g in expected:
                if r["stop"]:
                    counts["exact" if r["stop"] == expected[g] else "false"] += 1
                counts["positive" if expected[g] else "negative"] += 1
            else:
                assert g.startswith("beam")
                counts[r["role"]] += 1
                counts["earlierDate"] += int(int(r["prior_dates"]) > 0)
                counts["stop"] += int(bool(r["stop"]))
                for k in (
                    "date_exact",
                    "duration_exact",
                    "both",
                    "matched",
                    "same_history",
                ):
                    counts[k] += int(r[k])
            rows.append(
                {
                    "arm": arm,
                    **{
                        k: v
                        for k, v in r.items()
                        if k not in ("named", "prior_mentions")
                    },
                    "expected": expected.get(g, ""),
                }
            )
        print(arm, counts)
    save(notes / "extraction.csv", rows)
    for name in ("comparisons.csv", "grades.csv", "history.csv", "decisions.csv"):
        (notes / name).write_bytes((lab / name).read_bytes())
    files = ["spans.json", "claims.json", "grounded-lean.json", "grounded-cypher.json"]
    save(
        notes / "hashes.csv",
        [
            {"file": name, "sha256": sha(lab / name)}
            for name in files
            + ["select/" + f for f in files]
            + [
                "coverage.csv",
                "epoch/packets.json",
                "axes/packets.json",
                "spans/packets.json",
            ]
        ],
    )


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
