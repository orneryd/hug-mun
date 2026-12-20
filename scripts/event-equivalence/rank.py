"""Exploratory matching of short event descriptions. No pair labels in proposals."""

import math
import sys
from collections import defaultdict
from pathlib import Path

from clauses import csv_rows
from identity_slots_dates import verify
from line_evidence_audit import words
from measure import save
from reader import load
from timeline_axes import keywords

from equivalence_score import historic, results

RANKS = ("raw", "overlap", "cosine", "checked")


def propose(notes, folder):
    for f in ("inputs.csv", "seal.csv"):
        verify(notes, folder, f, "event-equivalence/history")
    by = defaultdict(list)
    pairs = load(folder / "text.json")
    scores = load(folder / "cosine.json")
    preds = csv_rows(folder / "predictions.csv")
    for r, idx in zip(preds, load(folder / "rows.json"), strict=True):
        name, i, j = r["name"], int(r["i"]), int(r["j"])
        assert (name, i, j) == (idx["name"], idx["i"], idx["j"])
        a, b = pairs[idx["ab"]]
        u, v = keywords(a), words(b)
        common = len(u & v)
        cos = scores[idx["ab"]]
        by[name].append(
            {
                "i": i,
                "j": j,
                "raw": int(common >= max(2, (len(v) + 1) // 2)),
                "overlap": common / math.sqrt(max(len(u) * len(v), 1)),
                "cosine": cos if cos is not None else -2.0,
                "checked": cos if cos is not None and not r["veto"] else -2.0,
            }
        )
    selections = {}
    for name, part in by.items():
        limit = sum(r["raw"] for r in part)
        for m in RANKS:
            ranked = sorted(part, key=lambda r, m=m: -r[m])
            leading = set()
            for rank, r in enumerate(ranked):
                key = (name, r["i"], r["j"])
                record = selections.setdefault(key, {})
                record[m] = int(rank < limit and r[m] > -2)
                record[m + "_first"] = int(r["i"] not in leading and r[m] > -2)
                leading.add(r["i"])
    return selections


def score(s, notes, out):
    selected = propose(notes, out / "history")
    labels, _ = historic(s, notes)
    by = defaultdict(lambda: {m: [0, 0, 0, 0] for m in RANKS})
    stat = {m: {"unjudged": 0, "proposed": 0, "first": 0} for m in RANKS}
    for key, r in selected.items():
        scope = key[0].rsplit("-", 1)[0]
        val = labels.get(key)
        for m in RANKS:
            stat[m]["proposed"] += r[m]
            if val is None:
                stat[m]["unjudged"] += r[m]
                continue
            yes, word = val
            assert r["raw"] == word
            by[scope][m][1 - yes + (1 - r[m]) * 2] += 1
            stat[m]["first"] += yes * r[m + "_first"]
    assert len(by) == 100 and labels.keys() <= selected.keys()
    save(out / "rank.csv", [{**row, **stat[row["rule"]]} for row in results(by, RANKS)])


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
