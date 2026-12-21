"""Rank intact candidate groups. No extra votes from explicitly cited relays."""

import json
import sys
from pathlib import Path

from build_links import groups
from cursor import wire
from examples import NOTES
from incident_cursor import deliver, options
from incident_follow import propose
from reports import table

from routes import choices, fuse, index


def run(s, prior, parse, out, priced=False):
    from cost import rankings

    parsed = json.loads(parse.read_text())
    raw = table(NOTES / "reports.csv")
    initial = {
        (row["stage"], row["source"], row["cap"]): row
        for row in json.loads((prior / "main/incidents.json").read_text())
        if row["arm"] == "initial"
    }
    results = []
    for case in propose(s / "evidence-stop-v1/native"):
        src = case["source"]
        stage = case["stage"]
        ordered = sorted(raw, key=lambda k: (int(raw[k]["received"]), k))
        keys = [
            k
            for k in ordered
            if stage != "arrival"
            or int(raw[k]["received"]) <= int(raw[src]["received"])
        ]
        spans = {k: parsed[k]["actions"] for k in keys}
        registry = groups(
            [raw[k] for k in keys], spans, {k: parsed[k]["names"] for k in keys}
        )
        links = index(
            keys, registry, [[v["id"] for v in g["items"]] for g in registry], spans
        )
        opts = options(case)
        assert set(opts) <= set(keys)
        view, _ = deliver(raw, case, 10**7, "local")
        fees = {json.loads(line)[0][0]: len(line) + 1 for line in view.splitlines()[1:]}
        for cap in (512, 1024):
            row = initial.pop((stage, src, cap))
            remaining = [k for k in fees if k not in row["links"]]
            paths = choices(
                links,
                [src],
                raw[src]["text"],
                {k: i for i, k in enumerate(remaining)},
                set(remaining),
            )
            orders = (
                rankings(
                    remaining, {u: [u] for u in remaining}, fees, paths["semantic"]
                )
                if priced
                else ((a, p, fuse(remaining, p)) for a, p in paths.items())
            )
            for arm, path, order in orders:
                chosen = dict(row["links"])
                left = 512
                for k in order:
                    if fees[k] <= left:
                        chosen[k] = opts[k]
                        left -= fees[k]
                assert row["decision"] is None and all(
                    chosen[k] == opts[k] for k in chosen
                )
                results.append(
                    {
                        **row,
                        "arm": arm,
                        "links": chosen,
                        "bytes": row["bytes"] + 512 - left,
                        "available": len(path),
                    }
                )
    assert not initial
    (out / "incidents.json").write_bytes(wire(results))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
