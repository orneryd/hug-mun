"""Check frozen baselines by named columns across both selection stages."""

import csv
import sys
from pathlib import Path


def rows(path):
    with path.open() as f:
        yield from csv.DictReader(f)


def compare(observed, expected, fields):
    for k in fields.split():
        assert observed[k] == expected[k], (k, observed, expected)


def check(previous, current, replies):
    for file, dims, fields in (
        ("sources", "group", "n complete got needed bytes"),
        ("details", "version metric", "n complete found targets"),
        ("access", "", "n bytes all_alternatives any_alternative"),
    ):

        def key(r, rate, dims=dims):
            return (rate, *(r[k] for k in dims.split()))

        path = file + ".csv"
        baseline = {
            key(r, r["percent"]): r
            for r in rows(previous / "prefix" / path)
            if r["cap"] == "128000" and r["policy"] == "wide"
        }
        baseline.update(
            {
                key(r, "100"): r
                for r in rows(previous / "analysis" / path)
                if r["cap"] == "128000"
                and r["policy"] in ("wide", "wide64")
                and r.get("reads", "64") == "64"
            }
        )
        for root in (current, replies):
            got = {
                key(r, r["percent"]): r for r in rows(root / path) if r["arm"] == "wide"
            }
            assert len(got) >= 4 and all(
                (str(rate),) in {x[:1] for x in got} for rate in (10, 25, 50, 100)
            )
            for k, r in got.items():
                if k[-1] in ("valid", "nonuser") and k[0] != "100":
                    continue
                compare(r, baseline[k], fields)
            if root == replies and file == "sources":
                for r in rows(root / path):
                    if r["group"] == "valid":
                        compare(r, got[key(r, r["percent"])], "n complete got needed")
                        assert r["lost"] == r["won"] == "0"
    baseline = {
        (r["stage"], r["arm"].split("_")[-1]): r
        for r in rows(previous / "prefix/incidents.csv")
        if r["cap"] == "1024"
    }
    baseline.update(
        {
            (r["stage"], "100"): r
            for r in rows(previous / "incidents.csv")
            if r["cap"] == "1024" and r["arm"] == "full"
        }
    )
    assert len(baseline) == 12
    for root in (current, replies):
        got = {
            (r["stage"], r["cap"]): r
            for r in rows(root / "incidents.csv")
            if r["arm"] == "wide"
        }
        assert got.keys() == baseline.keys()
        for k, r in got.items():
            compare(
                r,
                baseline[k],
                "n required firm_hits firm_extras open_hits open_extras exact exact_nonempty undated overflow payload",
            )
    print(
        "Control sources, values, alternatives, reply-only changes and fictional directions match."
    )


if __name__ == "__main__":
    check(*map(Path, sys.argv[1:]))
