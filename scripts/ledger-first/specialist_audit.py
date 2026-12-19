"""Exploratory diagnostics only. No score changes or model calls."""

import sys
from pathlib import Path

from clauses import csv_rows
from group_dispatch import TOKENS
from measure import save
from neighbor_trial import proof
from reader import load
from specialist_extract import fictional


def supported(x):
    p = x["proposed"]
    return x["source"] != p and p in x["mentioned"] and p in x["earlier"]


def audit(gn, jn, lab):
    reports, _ = fictional(gn)
    rows = []
    tests = []
    for mode, path in [
        ("literal", jn / "literal"),
        ("full", lab / "police/full/output"),
    ]:
        table = {r["id"]: r for r in csv_rows(path / "checked-timeline.csv")}
        for r in reports:
            s = r["id"]
            p = table[s]["origin"]
            if p == s:
                continue
            case = {
                "source": s,
                "proposed": p,
                "mentioned": TOKENS.findall(r["text"]),
                "earlier": [
                    x["id"] for x in reports if int(x["received"]) < int(r["received"])
                ],
            }
            tests.append(case)
            rows.append(
                {
                    "mode": mode,
                    "report": s,
                    "proposed": p,
                    "named": int(p in case["mentioned"]),
                    "earlier": int(p in case["earlier"]),
                    "retained": int(supported(case)),
                }
            )
    assert proof("PassJoin", tests) == [bool(r["retained"]) for r in rows]
    save(lab / "output/citations.csv", rows)
    records = {str(r["uid"]): r for r in load(lab / "records.json")}
    prior = {r["name"]: r for r in csv_rows(jn / "literal/pairs.csv")}
    rows = []
    for r in csv_rows(lab / "output/pairs.csv"):
        if r["prior"] == "0":
            continue
        chosen = [records[r["prior_" + side]] for side in "AB"]
        rows.append(
            {
                "name": r["name"],
                "literal_raw": prior[r["name"]]["prior"],
                "plain": r["plain"],
                "checked": r["constrained"],
                "raw_hints": sum(bool(x["prior"]) for x in chosen),
                "checked_hints": sum(bool(x["attached"]) for x in chosen),
            }
        )
    save(lab / "output/raw-success.csv", rows)


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
