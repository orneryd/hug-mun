"""Preserve vehicle and time correlations when projecting two sightings from one history."""

import json
import sys
from collections import Counter
from itertools import combinations, product
from pathlib import Path

from action_windows_revision import mask
from action_windows_tracks import compare, conflicts, consensus, domains, inputs, worlds
from clauses import csv_rows
from identity_slots_dates import verify
from line_evidence import STUDY
from measure import save, sha
from pair_alignment import HERE
from reader import load


def conclusions(rows):
    # Keep the two candidate sets identical across arms. Only their coupling changes.
    left = {x for x, _ in rows}
    right = {y for _, y in rows}
    for method, options in (("independent", product(left, right)), ("joint", rows)):
        pairs = list(options)
        for relation, values in (
            ("same", {int(x[0] == y[0]) for x, y in pairs}),
            ("order", {compare(x[1], y[1]) for x, y in pairs}),
        ):
            yield method, relation, values


def predict(notes, base, windows, lab, out):
    verify(notes, lab, "seal.csv", STUDY)
    items, spec, roads, reports = inputs(notes, windows)
    parts = load(lab / "fragments.json")
    for i, r in items.items():
        text = "".join(parts[r["id"]])
        assert text == reports[i]["text"]
        r["pattern"] = mask(r["pattern"], text)
    bad = conflicts(items, roads, base, out)
    last = max(
        [a[-1] for a in spec["anchors"]] + [r["received"] for r in items.values()]
    )
    rows = []
    checks = []
    previous = {
        (r["stage"], r["report"]): r
        for r in csv_rows(lab / "vehicles.csv")
        if r["policy"] == "linked"
    }
    for stage in ("arrival", "final"):
        for cut in (
            sorted({r["received"] for r in items.values()})
            if stage == "arrival"
            else [last]
        ):
            pool = domains(items, spec["anchors"], roads, cut)
            for cost in range(len(pool) + 1):
                histories = list(worlds(pool, bad, cost))
                if histories:
                    break
            for i in pool:
                if stage == "final" or cut == items[i]["received"]:
                    ref = previous[stage, items[i]["id"]]
                    assert (
                        int(ref["worlds"]) == len(histories)
                        and consensus({w[i][0] for w in histories}) == ref["pick"]
                    )
            for i, j in combinations(sorted(pool), 2):
                if (
                    stage == "arrival"
                    and max(items[i]["received"], items[j]["received"]) != cut
                ):
                    continue
                seen = {}
                options = {(w[i][:2], w[j][:2]) for w in histories}
                for method, rel, values in conclusions(options):
                    if method == "independent":
                        seen[rel] = values
                    else:
                        assert values <= seen[rel]
                    pick = consensus(values) if values else "X"
                    checks.append(
                        [
                            sorted(v + 1 for v in values),
                            0 if pick in ("U", "X") else pick + 2,
                        ]
                    )
                    rows.append(
                        {
                            "stage": stage,
                            "a": items[i]["id"],
                            "b": items[j]["id"],
                            "cut": cut,
                            "histories": len(histories),
                            "cost": cost,
                            "method": method,
                            "relation": rel,
                            "pick": pick,
                        }
                    )
    assert len(rows) == 1224
    save(out / "relations.csv", rows)
    (out / "consensus.jsonl").write_text("".join(json.dumps(x) + "\n" for x in checks))
    save(
        out / "seal.csv",
        [
            {"file": f, "sha256": sha(out / f)}
            for f in ("relations.csv", "consensus.jsonl")
        ],
    )


def score(notes, out):
    verify(notes, out, "seal.csv", HERE)
    key = {
        r["id"]: r
        for r in csv_rows(notes / "temporal-agreement/routes-key.csv")
        if r["origin"] == r["id"]
    }
    assert len(key) == 18
    tallies = {}
    for row in csv_rows(out / "relations.csv"):
        a, b = key[row["a"]], key[row["b"]]
        same = a["entity"] == b["entity"]
        truth = (
            int(same)
            if row["relation"] == "same"
            else compare(int(a["truth_minute"]), int(b["truth_minute"]))
        )
        c = tallies.setdefault(
            (row["stage"], row["method"], row["relation"]), Counter()
        )
        p = row["pick"]
        k = (
            "open"
            if p == "U"
            else "conflict"
            if p == "X"
            else "right"
            if p == str(truth)
            else "wrong"
        )
        c[k] += 1
        if same:
            c["same_" + k] += 1
    results = []
    for (stage, method, relation), c in tallies.items():
        assert sum(c[k] for k in ("right", "wrong", "open", "conflict")) == 153
        results.append(
            dict(
                stage=stage,
                method=method,
                relation=relation,
                **{
                    k: c[k]
                    for k in (
                        "right",
                        "wrong",
                        "open",
                        "conflict",
                        "same_right",
                        "same_wrong",
                        "same_open",
                        "same_conflict",
                    )
                },
            )
        )
    save(out / "reports.csv", results)


if __name__ == "__main__":
    {"predict": predict, "score": score}[sys.argv[1]](*map(Path, sys.argv[2:]))
