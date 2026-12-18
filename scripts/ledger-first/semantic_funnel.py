"""Post-freeze diagnostics for the full set. Do not send outcomes to the importer."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from clauses import csv_rows
from measure import save
from premise_ingest import DATE, identity
from semantic_ingest import cases, prepare, verify


def stages(p, r, x):
    return {
        "candidate": True,
        "separate": p["core"] != r["core"] and p["wording"] != r["wording"],
        "same_action": p["action"] == r["action"],
        "same_object": p["object"] == r["object"],
        "same_complement": p["tail"] == r["tail"],
        "same_count": p["count"] == r["count"],
        "compatible_time": all(not p[k] or not r[k] or p[k] == r[k] for k in DATE),
        "anchored": x["anchor"],
        "no_conflict": not x["conflict"],
        "unique": x["witnesses"] == 1,
    }


def explain(lab, notes):
    index = defaultdict(list)
    for x in csv_rows(lab / "full/links.csv"):
        if x["demo"] == "0":
            index[x["scope"]].append(x)
    counts = defaultdict(Counter)
    detail = []
    for scope, raw, rows, demo in cases(lab / "source", notes / "fixtures.csv"):
        if demo:
            continue
        claims = prepare(rows, raw)
        by_id = {r["id"]: r for r in claims}
        for row in index[scope]:
            p, r = by_id[int(row["p"])], by_id[int(row["r"])]
            assert all(identity(p)) and all(identity(r))
            flags, _ = verify(p, r, claims, row["vote"])
            ordered = stages(p, r, flags)
            assert all(ordered.values()) == flags["rule"] == (row["rule"] == "True")
            keep = True
            for k, ok in ordered.items():
                keep = keep and ok
                counts[k]["all"] += int(keep)
                counts[k]["proposed"] += int(keep and row["vote"] == "S")
            if row["vote"] == "S":
                detail.append(
                    {
                        "scope": scope,
                        "p": p["id"],
                        "r": r["id"],
                        "turn_p": p["turn"],
                        "turn_r": r["turn"],
                        "failed": " ".join(k for k, v in ordered.items() if not v),
                    }
                )
    save(notes / "funnel.csv", [{"stage": k, **v} for k, v in counts.items()])
    if detail:
        save(notes / "proposed.csv", detail)


if __name__ == "__main__":
    explain(*map(Path, sys.argv[1:]))
