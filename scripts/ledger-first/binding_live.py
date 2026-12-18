"""Select the predeclared same-property report pairs, then audit the Go trace."""

import gzip
import json
import re
import sys
from itertools import combinations
from pathlib import Path

from clauses import csv_rows
from measure import save, sha
from reader import digest, load


def select(lab, out):
    cases = []
    manifest = []
    for row in csv_rows(out / "stores.csv"):
        scope = row["scope"]
        path = lab / "stores" / (scope + ".json.gz")
        assert sha(path) == row["index_sha"]
        data = json.loads(gzip.decompress(path.read_bytes()))
        facts = [f for values in data.values() for f, _, ok in values if ok]
        choices = []
        for a, b in combinations(sorted(facts, key=lambda x: x["report"]), 2):
            if a["report"] + 1 >= b["report"] or (a["metric"], a["unit"]) != (
                b["metric"],
                b["unit"],
            ):
                continue
            shared = bool(a["subject"]) and a["subject"] == b["subject"]
            choices.append((not shared, a["report"], b["report"], a, b))
        if choices:
            different, _, _, a, b = min(choices, key=lambda x: x[:3])
            cases.append([a, b])
            manifest.append(
                {
                    "scope": scope,
                    "pair": digest([a, b]),
                    "same_subject_hint": int(not different),
                    "gap": b["report"] - a["report"] - 1,
                }
            )
    (lab / "cases.json").write_text(json.dumps(cases))
    save(out / "pairs.csv", manifest)
    print(len(cases), "eligible scopes")


def audit(lab, out):
    trace = []
    for line in (lab / "integrated.log").read_text().splitlines():
        if match := re.search(r": binding (\S+) (\d+) (\d+) (\d+) (\S+)$", line):
            scope, *rest = match.groups()
            assert rest == ["0", "3", "6", "review_tier"]
            trace.append(
                {
                    "scope": scope,
                    "initial": rest[0],
                    "after_snapshot": rest[1],
                    "after_live": rest[2],
                    "profile": rest[3],
                }
            )
    assert [r["scope"] for r in trace] == [
        x["scope"] for x in csv_rows(out / "pairs.csv")
    ]
    assert (
        len(trace) == len(load(lab / "cases.json")) > 0
        and (lab / "integrated.status").read_text().strip() == "0"
    )
    save(out / "live.csv", trace)
    print(len(trace), "integrated cases passed")


if __name__ == "__main__":
    func = {"select": select, "audit": audit}[sys.argv[1]]
    func(*map(Path, sys.argv[2:]))
