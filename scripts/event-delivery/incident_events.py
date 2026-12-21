"""Compact records retain directions together. Only intact source texts earn direction credit."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from cursor import wire
from examples import NOTES
from incident_cursor import deliver, options
from incident_follow import propose
from measure import save
from read_slot import words
from reports import table

from compact import ARMS, variants


def run(s, native, out):
    raw = table(NOTES / "reports.csv")
    actions = json.loads((s / "clause-paths-v1/main/fiction.json").read_text())
    fields = defaultdict(list)
    keys = list(raw)
    for u, x, y, unit, *xs in json.loads(
        (s / "field-observations-v1/parsed/fiction.json").read_text()
    ):
        k = keys[int(u[1:]) - 1]
        assert raw[k]["text"][x:y] == xs[-1]
        fields[k].append({"Lo": x, "Hi": y, "Unit": unit})
    rows = []
    count = defaultdict(Counter)
    for case in propose(native):
        src = case["source"]
        opts = options(case)
        data, _ = deliver(raw, case, 10**7, "local")
        seed, *rest = data.splitlines()
        index = {}
        costs = {}
        for line in rest:
            row, *directions = json.loads(line)
            k = row[0]
            assert directions == opts[k]
            assert case["stage"] != "arrival" or row[2] <= int(raw[src]["received"])
            choices, _ = variants(
                row, words(raw[src]["text"]), index, None, [], actions[k], fields[k], []
            )
            extra = len(line) + 1 - len(wire(row))
            costs[k] = {
                arm: (amount + extra, span) for arm, (amount, span) in choices.items()
            }
        for cap in (512, 1024):
            expected, _ = deliver(raw, case, cap, "local")
            for arm in ARMS:
                total = len(seed) + 1
                shown = {}
                partial = {}
                for k, variants_for_record in costs.items():
                    price, cut = variants_for_record[arm]
                    if total + price <= cap:
                        total += price
                        if cut:
                            partial[k] = cut
                        else:
                            shown[k] = opts[k]
                assert total <= cap and not shown.keys() & partial.keys()
                if arm == "whole":
                    assert total == len(expected) and list(shown) == [
                        json.loads(line)[0][0] for line in expected.splitlines()[1:]
                    ]
                count[case["stage"], cap, arm].update(
                    n=1, eligible=len(costs), partial=len(partial), full=len(shown)
                )
                rows.append(
                    {
                        "stage": case["stage"],
                        "source": src,
                        "cap": cap,
                        "arm": arm,
                        "links": shown,
                        "partial": partial,
                        "overflow": False,
                        "bytes": total,
                        "decision": None,
                    }
                )
    assert len(rows) == 54 * 2 * len(ARMS)
    (out / "incidents.json").write_text(json.dumps(rows, sort_keys=True))
    save(
        out / "reports.csv",
        [dict(stage=t, cap=b, arm=a, **v) for (t, b, a), v in count.items()],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
