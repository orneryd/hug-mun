"""Score synthetic targets only after the treatment trace is complete."""

import sys
from collections import defaultdict
from pathlib import Path

from clauses import csv_rows
from measure import save, sha


def summarize(lab, notes):
    by_case = defaultdict(list)
    for x in csv_rows(lab / "links.csv"):
        if x["set"] != "beam":
            by_case[x["set"], x["scope"]].append(x)
    out = []
    for x in csv_rows(notes / "transfer.csv"):
        (item,) = by_case.pop(("transfer", x["case"]))
        out.append(
            {
                "set": "transfer",
                "case": x["case"],
                "target": x["target"],
                "old": int(item["old_rule"] == "True"),
                "clipped": int(item["clip_state"] == "verified"),
                "extended": int(item["state"] == "verified"),
                "state": item["state"],
                "joint": "",
            }
        )
    for x in csv_rows(notes.parent / "temporal-semantic/fixtures-results.csv"):
        rows = by_case.pop(("prior", x["case"]), [])
        assert bool(rows) == bool(int(x["candidate"]))
        out.append(
            {
                "set": "prior",
                "case": x["case"],
                "target": "verified" if x["target"] == "1" else "withhold",
                "old": int(x["rule"]),
                "clipped": int(any(r["clip_state"] == "verified" for r in rows)),
                "extended": int(any(r["state"] == "verified" for r in rows)),
                "state": " ".join(sorted({r["state"] for r in rows})) or "no pair",
                "joint": int(any(r["joint"] == "True" for r in rows)),
            }
        )
    assert not by_case and len(out) == 38
    save(notes / "controls.csv", out)
    for tag in ("transfer", "prior"):
        for target in (True, False):
            sample = [
                x
                for x in out
                if x["set"] == tag and (x["target"] == "verified") == target
            ]
            print(
                tag,
                target,
                len(sample),
                {k: sum(x[k] for x in sample) for k in ("old", "clipped", "extended")},
            )
    files = [
        "selection.csv",
        "coverage.csv",
        "grades.csv",
        "temporal.csv",
        "links.csv",
        *sorted(str(p.relative_to(lab)) for p in lab.glob("*/packets.json")),
    ]
    assert len(files) == 11
    save(notes / "hashes.csv", [{"path": f, "sha256": sha(lab / f)} for f in files])


if __name__ == "__main__":
    summarize(*map(Path, sys.argv[1:]))
