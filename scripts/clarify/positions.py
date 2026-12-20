"""Check the mapping rather than trusting a decoded answer letter."""

import sys
from collections import defaultdict
from pathlib import Path

from clauses import csv_rows
from measure import save
from reader import load

from review import mapping


def run(out):
    requests = {r["id"]: r for r in load(out / "requests.json")}
    targets = {r["id"]: r for r in csv_rows(out / "expected.csv")}
    results = csv_rows(out / "letters/votes.csv")
    assert len(results) == 636
    totals = []
    for arm in ("short", "evidence"):
        votes = defaultdict(dict)
        safe = right = 0
        per = []
        for rotation in range(3):
            n = 0
            for row in results:
                if row["arm"] != arm or int(row["rotation"]) != rotation:
                    continue
                k = row["id"]
                got = mapping(requests[k], rotation)[row["letter"]]
                assert got == row["advice"] and rotation not in votes[k]
                t = targets[k]
                first, *who = got.split()
                ok = first == t["expected"] and (
                    first != "ASK" or who[0] in t["allowed"].split()
                )
                votes[k][rotation] = (got, ok, row["letter"])
                n += ok
                safe += int(first != "CHECK" or t["expected"] == "CHECK")
            per.append(n)
            right += n
        assert votes.keys() == requests.keys() and all(
            len(r) == 3 for r in votes.values()
        )
        totals.append(
            {
                "arm": arm,
                "questions": len(votes),
                "total": len(votes) * 3,
                "correct": right,
                "unsafe": len(votes) * 3 - safe,
                "first": per[0],
                "second": per[1],
                "third": per[2],
                "stable": sum(
                    len({r[0] for r in v.values()}) == 1 for v in votes.values()
                ),
                "all_correct": sum(
                    all(r[1] for r in v.values()) for v in votes.values()
                ),
                "same_letter": sum(
                    len({r[2] for r in v.values()}) == 1 for v in votes.values()
                ),
            }
        )
    save(out / "rotation.csv", totals)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
