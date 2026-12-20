"""Derive explanation groups before consulting the key. Simulate single-source withdrawals."""

import json
import subprocess
import sys
from pathlib import Path

from action_windows_tracks import domains
from clauses import csv_rows
from discover import save, sha
from intact_police import explain, options
from witness import conflicts, inputs, mask


def single(choices):
    return next(iter(choices)) if len(choices) == 1 else ""


def run(s, notes, out):
    items, spec, roads, texts = inputs(notes, s / "repeated-events-v1/windows")
    for i, r in items.items():
        r["pattern"] = mask(r["pattern"], texts[i]["text"])
    bad = conflicts(items, roads, out / "native", out)
    ids = {i: r["id"] for i, r in items.items()}
    indices = {k: i for i, k in ids.items()}
    anchors = [
        a
        for a in spec["anchors"]
        if a[-1] <= min(r["received"] for r in items.values())
    ]
    pool = domains(items, anchors, roads, max(r["received"] for r in items.values()))
    groups = {}
    known = {}
    pair = {}
    supports = []
    for r in csv_rows(out / "witness.csv"):
        if r["stage"] != "final":
            continue
        k = r["subject_report"]
        i = indices[k]
        alone, full, minima = explain(pool, bad, i)
        assert set(r["possible"].split()) == full
        known[k] = single(full)
        # A solver-selected report pair must contain the target before it can contribute.
        picked = r["solver"].split()
        helper = [indices[x] for x in picked if x != k] if k in picked else []
        pair[k] = single(options(pool, bad, i, helper))
        groups[k] = [sorted(ids[j] for j in m) for m in minima] if known[k] else []
        supports.append(
            {
                "target": k,
                "alone": single(alone),
                "pair": pair[k],
                "full": known[k],
                "groups": len(groups[k]),
                "min_helpers": len(minima[0]),
                "required": " | ".join(" ".join(p) for p in groups[k]),
            }
        )
    save(out / "support.csv", supports)
    batch = [
        {"Reports": list(groups), "Remove": [lost] if lost else [], "Groups": groups}
        for lost in ["", *groups]
    ]
    with (out / "bundle.log").open("w") as log:
        proc = subprocess.run(
            [out / "bundle"],
            input=json.dumps(batch),
            text=True,
            stdout=subprocess.PIPE,
            stderr=log,
            check=True,
        )
    outputs = [json.loads(x) for x in proc.stdout.splitlines() if x.startswith("{")]
    tests = []
    for req, alive in zip(batch, outputs, strict=True):
        lost = next(iter(req["Remove"]), "")
        assert set(alive) == set(groups) - {lost}
        for k, found in sorted(alive.items()):
            expected = {
                f"g-{k}-{j}": group
                for j, group in enumerate(groups[k])
                if lost not in group
            }
            assert found == expected
            i = indices[k]
            full = options(pool, bad, i, [j for j in pool if j != i and ids[j] != lost])
            assert full
            if found:
                chosen = min(found.values())
                reduced = options(pool, bad, i, [indices[x] for x in chosen])
                assert reduced == full == {known[k]}
                assert (
                    sum(16 + len(texts[indices[x]]["text"]) for x in [k, *chosen])
                    <= 16000
                )
            if lost:
                tests.append(
                    {
                        "lost": lost,
                        "target": k,
                        "before": known[k],
                        "after": single(full),
                        "options": len(full),
                        "first": known[k] if f"g-{k}-0" in found else "",
                        "all_min": known[k] if found else "",
                        "groups_left": len(found),
                    }
                )
    assert len(tests) == 18 * 17
    save(out / "withdrawals.csv", tests)


def score(notes, out, pub):
    truth = {
        r["id"]: r["entity"]
        for r in csv_rows(notes / "temporal-agreement/routes-key.csv")
        if r["origin"] == r["id"]
    }
    assert len(truth) == 18
    for name in ("withdrawals.csv", "support.csv"):
        assert sha(out / name) == sha(pub / name)
    cases = csv_rows(out / "withdrawals.csv")
    rows = []
    for m in ("before", "first", "all_min", "after"):
        rows.append(
            {
                "policy": m,
                "n": len(cases),
                "matches_key": sum(r[m] == truth[r["target"]] for r in cases),
                "wrong_vehicle": sum(
                    bool(r[m]) and r[m] != truth[r["target"]] for r in cases
                ),
                "ambiguous": sum(int(r["options"]) > 1 for r in cases),
                "conflicts": sum(r["options"] == "0" for r in cases),
                "held": sum(not r[m] for r in cases),
                "unsupported": sum(bool(r[m]) and r[m] != r["after"] for r in cases),
                "missed": sum(bool(r["after"]) and not r[m] for r in cases),
                "new_holds": sum(bool(r["before"]) and not r[m] for r in cases),
            }
        )
    save(out / "robustness.csv", rows)


if __name__ == "__main__":
    {"run": run, "score": score}[sys.argv[1]](*map(Path, sys.argv[2:]))
