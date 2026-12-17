"""Single-pair synthetic interventions. No BEAM inputs or training."""

import sys
from pathlib import Path

from clauses import NOTES, csv_rows
from context_read import capped, client
from contextual import classify
from dual_graph import decisions, fixture, gate
from measure import save


def controls(work, out):
    directory = work / "controls"
    directory.mkdir(exist_ok=True)
    rows = []
    original = csv_rows(NOTES / "dual" / "fixtures.csv")
    with client() as cli, gate() as apply:
        for i, (pair, older) in enumerate(
            zip(original, csv_rows(out / "earlier.csv"), strict=True)
        ):
            assert int(older["index"]) == i
            x = {
                "id": str(i),
                "earlier": [{"quote": older["earlier"]}],
                "current": [pair["left"], pair["right"]],
            }
            votes = classify(cli, directory, x, i)
            items = [
                {**fixture(i, pair), "vote": votes[arm]} for arm in ("alone", "context")
            ]
            plain, context = decisions(items, apply)
            rows.append(
                {
                    "index": i,
                    "condition": older["condition"],
                    "expected": pair["expected"],
                    **votes,
                    "alone_link": plain["linked"],
                    "context_link": context["linked"],
                    "rule": plain["rule"],
                }
            )
    save(out / "controls.csv", rows)


if __name__ == "__main__":
    (controls if sys.argv[1] == "controls" else capped)(*map(Path, sys.argv[2:]))
