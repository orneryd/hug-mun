"""Exploratory format intervention and exhaustive acceptance bound, with fixed evidence."""

import sys
from itertools import product
from pathlib import Path

import httpx
from clauses import csv_rows
from measure import save, sha
from reader import digest
from window_pack import questions
from witness_gate import requests, witness
from witness_reader import body, cases, collect, mark


def options(event, sources, requested):
    if not event or not event["year"]:
        return set()
    _, words, dates = mark(sources[str(event["turn"])])
    accepted = set()
    for j, (_, _, m, d, y) in enumerate(dates, 1):
        if (m, d, y) != (event["month"], event["day"], event["year"]):
            continue
        for i, role in product(range(1, len(words) + 1), "OSD"):
            hit = witness(event, sources, f"{role}{i}/{j}", requested)
            if hit.reason == "accept":
                accepted.add(hit.key)
    return accepted


def run(s, notes, lab, archive=None):
    trial = notes / "temporal-source-witness"
    for row in csv_rows(trial / "seal.csv"):
        assert sha(trial / row["file"]) == row["sha256"]
    saved = csv_rows(trial / "pointers.csv")
    sample = [r["name"] for r in saved[:20]]
    original = {r["name"]: r for r in saved}
    asks = questions(s, notes)
    panel = {}
    for n, data, sources, control in cases(s, notes):
        assert digest(body(data, sources, control)) == original[n]["request"]
        if not control:
            panel[n] = data, sources
    assert len(panel) == 200
    cached = {(r["name"], r["arm"]): r for r in csv_rows(archive)} if archive else {}
    outcomes = []
    with httpx.Client(
        base_url="http://127.0.0.1:19236", trust_env=False, timeout=90
    ) as client:
        for i, n in enumerate(sample):
            for arm in ("seven", "none")[:: (-1 if i % 2 else 1)]:
                payload = body(*panel[n], False)
                first = payload["messages"][0]
                msg = first["content"]
                assert msg.count("4:shipped") == msg.count("O4/1") == 1
                first["content"] = (
                    msg.replace("4:shipped", "7:shipped").replace("O4/1", "O7/1")
                    if arm == "seven"
                    else msg.split(" Example for ")[0]
                )
                if archive:
                    row = cached.pop((n, arm))
                    assert row["request"] == digest(payload)
                    outcomes.append(row)
                else:
                    outcomes.append(
                        {"name": n, "arm": arm, **collect(client, payload, False)}
                    )
            print(i + 1, "pairs")
    assert not cached
    save(lab / "examples.csv", outcomes)
    rows = []
    for n, (data, sources) in panel.items():
        a, b = [
            options(e, sources, q)
            for e, q in zip(data["timeline"], requests(asks[n]), strict=True)
        ]
        rows.append(
            {
                "name": n,
                "left_dates": len(a),
                "right_dates": len(b),
                "possible": int(any(x != y for x, y in product(a, b))),
            }
        )
    save(lab / "bound.csv", rows)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
