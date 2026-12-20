"""Compute determining observations over the fictional final history set."""

import sys
from collections import defaultdict
from itertools import combinations
from pathlib import Path

from action_windows_tracks import compare, worlds
from clauses import csv_rows
from identity_slots_dates import verify
from measure import save, sha
from reports_audit import grade, study
from witness import conflicts, domains, inputs, mask


def unknown(outputs):
    return sum(len(set(values)) > 1 for values in zip(*outputs, strict=True))


def remaining(inputs, outputs, fields):
    groups = defaultdict(list)
    for data, result in zip(inputs, outputs, strict=True):
        groups[tuple(data[k] for k in fields)].append(result)
    if not groups:
        raise ValueError("conflict")
    return [unknown(group) for group in groups.values()]


def minimum(inputs, outputs, keys):
    for n in range(len(keys) + 1):
        valid = [
            fields
            for fields in combinations(keys, n)
            if not max(remaining(inputs, outputs, fields))
        ]
        if valid:
            return valid
    raise ValueError("fields do not suffice")


def audit(items, hist, out):
    keys = sorted(items)
    inputs = []
    outputs = []
    for w in hist:
        inputs.append(
            {
                items[k]["id"] + "." + f: w[k][n]
                for k in keys
                for n, f in enumerate(("vehicle", "minute"))
            }
        )
        outputs.append(
            tuple(w[k][0] for k in keys)
            + tuple(compare(w[i][1], w[j][1]) for i, j in combinations(keys, 2))
        )
    varying = [k for k in inputs[0] if len({x[k] for x in inputs}) > 1]
    sets = minimum(inputs, outputs, varying)
    choices = [
        ("none", []),
        ("vehicle", [k for k in varying if k.endswith("vehicle")]),
        ("minute", [k for k in varying if k.endswith("minute")]),
    ]
    choices.extend(("single", [k]) for k in varying)
    choices.extend(("minimum", fields) for fields in sets)
    rows = []
    for kind, fields in choices:
        gaps = remaining(inputs, outputs, fields)
        rows.append(
            {
                "kind": kind,
                "fields": " ".join(fields),
                "histories": len(hist),
                "patterns": len(set(outputs)),
                "answers": len(gaps),
                "min_unknown": min(gaps),
                "max_unknown": max(gaps),
            }
        )
    save(out / "requests.csv", rows)


def run(s, notes, prior, out):
    out.mkdir()
    study(s, notes, prior, out)
    verify(notes, out, "police-seal.csv", "topic-history")
    grade(notes, out)
    assert sha(out / "police.csv") == sha(notes / "topic-history/police.csv")
    data = csv_rows(out / "orders.csv")
    originals = {
        (r["stage"], r["a"], r["b"]): r["order"] for r in data if r["method"] == "Pair"
    }
    base = prior / "reports/vehiclesRun"
    ranks = {
        (r["stage"], r["subject"]): set(r["raw"].split())
        for r in csv_rows(base / "selection.csv")
        if r["method"] == "flat"
    }
    # Keep direct evidence when the path has no intermediate report.
    items, spec, roads, texts = inputs(notes, s / "repeated-events-v1/windows")
    for i, r in items.items():
        r["pattern"] = mask(r["pattern"], texts[i]["text"])
    assert (
        sum(
            len(r["text"]) + 16
            for r in csv_rows(notes / "temporal-agreement/reports.csv")
        )
        <= 16000
    )
    ids = {r["id"]: r["received"] for r in items.values()}
    for r in list(data):
        if r["method"] != "flat":
            continue
        stage, a, b = r["stage"], r["a"], r["b"]
        direct = ranks["arrival" if stage == "arrival" else "final", b]
        if stage == "arrival":
            assert all(ids[k] <= ids[b] for k in direct)
        assert a in direct
        guided = originals[stage, a, b]
        assert guided == "U" or guided == r["order"]
        data.append(
            r | {"method": "retain", "order": r["order"] if guided == "U" else guided}
        )
    joined = out / "joined"
    joined.mkdir()
    for f in ("choices.csv", "provenance.csv"):
        (joined / f).symlink_to(out / f)
    save(joined / "orders.csv", data)
    save(
        joined / "police-seal.csv",
        [
            {"file": f, "sha256": sha(joined / f)}
            for f in ("choices.csv", "provenance.csv", "orders.csv")
        ],
    )
    grade(notes, joined)
    cut = max(ids.values())
    bad = conflicts(items, roads, base / "vehicles/native", joined)
    hist = list(worlds(domains(items, spec["anchors"], roads, cut), bad, 0))
    audit(items, hist, out)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
