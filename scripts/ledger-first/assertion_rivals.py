"""Exposed follow-up. Freeze rival and referent decisions before checking quantities."""

import re
import sys
from pathlib import Path

from assertion_trial import read_index
from assertion_walk import evaluate, insert, select
from clauses import csv_rows
from endpoint_refs import fragments
from independent_gate import accepts
from leads_luna import write
from measure import save, sha
from neighbor_trial import proof
from reader import load
from resolve_audit import labels


def run(f, lab, prev):
    controls = {
        r["name"]: r for r in csv_rows(lab / "decisions.csv") if r["arm"] == "linked"
    }
    ranks = load(prev / "ranks.json")
    base = load(prev / "split/packets.json")
    cases = []
    records = []
    for row in csv_rows(lab / "inventory.csv"):
        path = f / "inputs" / (row["scope"] + ".json")
        assert sha(path) == row["input"]
        raw = dict(load(path))
        idx = read_index(lab, row)
        for j in (1, 2):
            name = f"{row['scope']}-{j}"
            item = base[name]
            refs = fragments(item["question"])
            if not refs:
                continue
            for mode in ("original", "eligible", "referent"):
                case, picks = select(
                    row["scope"],
                    refs,
                    [ranks[name + k]["rrf"] for k in "AB"],
                    idx,
                    "linked",
                    eligible=mode != "original",
                    source=raw if mode == "referent" else None,
                )
                cases.append(case)
                days = evaluate(case)
                r = {"name": name, "arm": mode}
                for side, (info, x) in zip("ab", picks, strict=True):
                    r[side] = x["key"] if accepts(info) else ""
                    r["turn_" + side] = info["turn"] if accepts(info) else ""
                    if mode == "original":
                        assert r[side] == controls[name][side]
                # Do not send any changed packet to a model for this diagnostic.
                r.update(days=days or "", fits=int(insert(item, picks, days) != item))
                records.append(r)
    assert len(cases) == 498 and proof("AssertionWalk", cases) == [
        evaluate(c) for c in cases
    ]
    write(lab / "rivals.json", cases)
    save(lab / "rivals.csv", records)


def audit(lab, base, overlay, notes):
    gold = {name: g for name, _, _, g in labels(base)}
    rows = list(csv_rows(lab / "rivals.csv"))
    for r in rows:
        name = r["name"]
        scope, j = name.rsplit("-", 1)
        g = gold[name]
        for i, side in enumerate("ab"):
            t = r["turn_" + side]
            r["cited_" + side] = int(int(t) in g[i]) if g and t else ""
        for key, folder in (
            ("original_days", base / "data"),
            ("corrected_days", overlay),
        ):
            r[key] = ""
            if r["days"]:
                q = load(folder / scope / "rubrics.json")["temporal_reasoning"][
                    int(j) - 1
                ]
                values = re.findall(
                    r"\b([0-9]+)\s+days?\b", " ".join(q["rubric"]), re.IGNORECASE
                )
                r[key] = int(values == [r["days"]]) if len(values) == 1 else "ambiguous"
    save(notes / "rivals.csv", rows)
    for mode in ("original", "eligible", "referent"):
        r = [x for x in rows if x["arm"] == mode]
        print(
            mode,
            "accepted",
            sum(bool(x[k]) for x in r for k in "ab"),
            "cited",
            sum(x["cited_" + k] == 1 for x in r for k in "ab"),
        )
        print(
            [
                (
                    x["name"],
                    x["days"],
                    x["fits"],
                    x["original_days"],
                    x["corrected_days"],
                )
                for x in r
                if x["days"]
            ]
        )


if __name__ == "__main__":
    {"run": run, "audit": audit}[sys.argv[1]](*map(Path, sys.argv[2:]))
