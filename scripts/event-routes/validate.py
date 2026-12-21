"""Cross-check the three sealed runs. No sources or scoring labels in this audit."""

import csv
import sys
from pathlib import Path

from routes import SIZES


def table(root, name):
    with (root / (name + ".csv")).open() as stream:
        return list(csv.DictReader(stream))


def projection(rows, arms):
    return sorted(tuple(row.values()) for row in rows if row["arm"] in arms)


def validate(main, cost, reserve):
    for folder in (main, cost, reserve):
        rows = table(folder, "coverage")
        cases = {(r["cap"], r["page"], r["arm"]) for r in rows}
        assert len(cases) == (5 if folder == reserve else 6) * 4
        assert {int(p) for _, p, _ in cases} == set(SIZES)
        for cut, extent, arm in cases:
            scores = {
                row["metric"]: row
                for row in rows
                if (row["cap"], row["page"], row["arm"]) == (cut, extent, arm)
            }
            assert (
                int(scores["full"]["n"]) == 1733
                and int(scores["full"]["required"]) == 9894
            )
            categories = [
                v
                for k, v in scores.items()
                if k != "full" and not k.startswith(("original_", "corrected_"))
            ]
            for field in ("n", "required", "hits", "complete"):
                assert sum(int(v[field]) for v in categories) == int(
                    scores["full"][field]
                )
        for row in table(folder, "activity"):
            assert int(row["requests"]) == 2000 and int(row["bytes"]) <= 2000 * int(
                row["page"]
            )
            if row["arm"] in ("whole", "quarter", "half"):
                assert int(row["pending"]) == int(row["new_gaps"]) == 0
        for row in table(folder, "incidents"):
            assert int(row["n"]) == 18 and int(row["firm_extras"]) == 0
            assert int(row["payload"]) <= 18 * (int(row["cap"]) + 512)
        for row in table(folder, "fiction"):
            assert int(row["abstain"]) == 18
    for name in ("coverage", "incidents"):
        for left, right, arms in [
            (main, cost, {"ordinary", "semantic"}),
            (cost, reserve, {"ordinary", "priced"}),
        ]:
            assert projection(table(left, name), arms) == projection(
                table(right, name), arms
            )
    print("All comparisons preserve controls and denominators.")


if __name__ == "__main__":
    validate(*map(Path, sys.argv[1:]))
