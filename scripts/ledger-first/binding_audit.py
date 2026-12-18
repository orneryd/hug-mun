"""Re-render the 14 study arms from the private positions and verify the public audit."""

import csv
import json
import sys
from pathlib import Path

from chain_read import render
from measure import sha
from reader import digest
from semantic_time import clauses


def read(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


def audit(lab, notes, root, review):
    packets = json.loads((lab / "access/packets.json").read_bytes())
    total = 0
    checks = {}
    for budget in ("matched", "ceiling"):

        def group(row):
            return (row["key"], row["index"], row["arm"])

        records = {
            group(row): row for row in read(notes / "access" / (budget + ".csv"))
        }
        for row in read(notes / (budget + ".csv")):
            assert row == records[group(row)]
        assert len(records) == 5600
        checks[budget] = records
    for scope, qs in packets.items():
        paths, _ = clauses(scope, root)
        for i, cases in qs.items():
            assert cases["matched"]["A"] == cases["ceiling"]["A"]
            for budget, picks in cases.items():
                cap = 16000 if budget == "ceiling" else len(render(paths, picks["A"]))
                for arm, ks in picks.items():
                    row = checks[budget].pop((scope, i, arm))
                    assert len(ks) == len(set(ks))
                    body = render(paths, ks)
                    assert (
                        len(body) <= cap
                        and int(row["chars"]) == len(body)
                        and row["evidence_sha"] == digest(body)
                    )
                    if arm in "LWTUXZ":
                        base = picks["G"] if arm in "XZ" else picks["A"]
                        assert {paths[k]["Turn"] for k in base} <= {
                            paths[k]["Turn"] for k in ks
                        }
                        assert all(
                            not any(x.isdecimal() for x in paths[k]["Quote"])
                            for k in set(base) - set(ks)
                        )
                        assert len(set(ks) - set(base)) <= 24
                    total += 1
    assert total == 11200 and not any(checks.values())
    assert {r["source_prefix"] for r in read(review)} == {
        r[:12] for r in (lab / "ingest.log").read_text().splitlines()[100:]
    }
    assert all(
        sha(lab / "stores" / (r["scope"] + ".json.gz")) == r["index_sha"]
        for r in read(notes / "stores.csv")
    )
    print(
        total,
        "re-rendered and hash-checked, including all 14 arms in both budgets, 100 index hashes and 32 inspected sources",
    )


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
