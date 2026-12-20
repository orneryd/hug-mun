"""Exploratory post-score inspection of the unchanged temporal checker."""

import sys
from datetime import date
from pathlib import Path

from clauses import csv_rows
from comparable import archive, literal
from contradiction_trial import records
from fact_times import ROLES, read_claim, supports
from fact_times_trial import questions
from measure import save
from reader import digest
from reconstruct_luna import inputs


def audit(s, notes, lab, prior):
    out = lab / "output"
    typed = dict(questions(s, notes, False))
    changed = {
        (r["name"], r["side"]): r
        for r in csv_rows(out / "changes.csv")
        if r["arm"] == "both"
    }
    rows = []
    for n, _, _, _, bank in records(s, notes, prior / "prior"):
        for i, k in enumerate("ab"):
            if (n, k) not in changed:
                continue
            r = changed[n, k]
            uid = int(r["new"]) // 2
            if not uid:
                continue
            w = bank[uid]
            year = w.src["year"]
            value = date(year, *divmod(w.src["day"], 100)).toordinal() if year else 0
            c = read_claim(w.words, uid, w.turn, value, primary=False)
            q = typed[n][0][i]
            rows.append(
                {
                    "name": n,
                    "side": k,
                    "day_match": r["new_day"],
                    "year_present": int(bool(year)),
                    "question_role": ROLES[q.role],
                    "parsed_role": ROLES[c.role if c else 0],
                    "direct_support": int(supports(q, c)),
                    "verified": r["verified"],
                }
            )
    save(out / "bindings.csv", rows)
    raw = archive(s, notes, notes / "temporal-comparable/proposals.csv")
    seen = {
        (r["report"], r["arm"]): r
        for r in csv_rows(out / "sightings.csv")
        if r["cut"] == "final"
    }
    dispatch = []
    for key, words in inputs(s, notes):
        if key[0] == "beam":
            break
        if key[0] != "fiction":
            continue
        rid = key[1]
        c = raw["fiction", digest(words)]["a"]
        x, y = seen[rid, "checked"], seen[rid, "luna"]
        dispatch.append(
            {
                "report": rid,
                "location_tokens": len(literal(words, c, "place")),
                "location_resolved": int(bool(y["place"])),
                "fragment_tokens": len(literal(words, c, "identifier")),
                "uncertain": int(c["uncertain"]),
                "checked_symbols": 5 - x["pattern"].count("?"),
                "luna_symbols": 5 - y["pattern"].count("?"),
                "previous": x["reason"],
                "current": y["reason"],
            }
        )
    save(out / "report-fields.csv", dispatch)


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
