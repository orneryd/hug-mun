"""Measure what a field check can miss, using the source's other native predicate spans."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from measure import save

from substitute import allowed


def audit(s, native, out):
    totals = defaultdict(Counter)
    root = s / "action-rows-v1/replay"
    disputes = json.loads((root / "disputes.json").read_text())
    with (s / "field-observations-v1/final/fields.jsonl").open() as f:
        for record in map(json.loads, f):
            scope = record["scope"]
            name = scope + ".json"
            observations = defaultdict(list)
            for k, l, r, *_ in record["values"]:
                observations[k].append((l, r))
            actions = json.loads((root / "spans" / name).read_text())["spans"]
            fields = defaultdict(list)
            for item in json.loads((native / "bindings" / name).read_text()):
                fields[item["Source"]].append((item["Lo"], item["Hi"]))
            for packet in json.loads((out / "results" / name).read_text()):
                for cap, plans in packet.items():
                    for arm in ("indexed", "users", "notice"):
                        prior = plans["review"]
                        assert [k for k, _, _ in prior] == [
                            k for k, _, _ in plans[arm][: len(prior)]
                        ]
                        for k, _, span in plans[arm]:
                            if span is None:
                                continue
                            assert k in actions and allowed(
                                span, fields[k], bool(disputes[scope].get(k))
                            )
                            assert arm == "users" or fields[k]
                            l, r = span
                            missed = [
                                a for a in actions[k] if not l <= a[2] < a[3] <= r
                            ]
                            left_out = sum(
                                not l <= a < b <= r for a, b in observations[k]
                            )
                            totals[cap, arm].update(
                                excerpts=1,
                                bound=len(fields[k]),
                                observed=len(observations[k]),
                                outside_observations=left_out,
                                predicates=len(actions[k]),
                                outside_predicates=len(missed),
                                outside_negated=sum(
                                    "negative_cue" in a[7] for a in missed
                                ),
                                missing_any=int(bool(missed)),
                                missing_negated=int(
                                    any("negative_cue" in a[7] for a in missed)
                                ),
                            )
    save(
        out / "omitted.csv",
        [dict(cap=c, arm=a, **row) for (c, a), row in totals.items()],
    )


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
