"""Use blind proposed events as separate searches over reached source reports."""

import json
import math
import sys
from collections import defaultdict
from pathlib import Path

from blend import merge
from identity_slots_dates import verify
from measure import save, sha
from packet import bank_for, checks
from reader import load
from repeat import unpack
from span_read import inputs
from timeline_axes import keywords

ARMS = ("question", "visible", "flat", "Pair")
CONTROLS = ("linked", "source", "prior", "direct")


def follow(bank, record, queries, mode):
    rows = (
        record["prior"]["rows"]
        + record["flatDirect" if mode == "flat" else "direct"]["rows"]
    )
    source = record["source"]["rows"]
    keys = sorted({r[0] for r in rows}, key=lambda k: int(k[1:]))
    visible = {(k, j) for k, j, l, h in rows if not l and h == len(bank[k][j][2])}
    offers = {}
    for k in keys:
        for j, (_, _, text, *_) in enumerate(bank[k]):
            if not text or (mode == "visible" and (k, j) not in visible):
                continue
            offers[k, j] = keywords(text)
    # Equal rank on two different lines earns equal priority. Never infer
    # agreement from repetition or use a generated sentence as a source.
    priority = defaultdict(float)
    for q in queries:
        if not q:
            continue
        matches = [
            (len(ws & q) / math.sqrt(4 + len(ws)), key)
            for key, ws in offers.items()
            if ws & q
        ]
        for rank, (_, key) in enumerate(sorted(matches, key=lambda x: -x[0])):
            priority[key] = max(priority[key], 100 / (rank + 1))
    extras = [[k, j, 0, len(bank[k][j][2])] for k, j in priority]
    for k, j, _, _ in source:
        priority.setdefault((k, j), 0.0)
    page, info = merge(bank, priority, source, extras, [], [], False, False)
    info["new"] = sum((k, j) not in visible for k, j, _, _ in page["rows"])
    return page, info


def select(s, saved, notes, out):
    prior = saved / "beam"
    verify(notes, prior, "seal.csv", "chain-gaps")
    verify(notes, saved / "ground", "inputs.csv", "event-equivalence/ground")
    pairs = load(saved / "ground/text.json")
    by = defaultdict(dict)
    for r in load(saved / "ground/rows.json"):
        by[r["name"]][r["i"]] = keywords(pairs[r["ab"]][1])
    graphs, _ = checks(notes)
    files = []
    stats = []
    (out / "pack").mkdir()
    for scope, _, qs, _ in inputs(s, notes):
        bank = bank_for(s / "event-spans-v1", scope, graphs[scope])
        old = load(prior / "pack" / (scope + ".json"))
        data = {}
        for n, item in enumerate(qs, 1):
            name = f"{scope}-{n}"
            record = old[name]
            page = {m: record[m] for m in CONTROLS}
            stats_row = {"name": name}
            for m in ARMS:
                if name in by:
                    queries = (
                        [keywords(item["question"])]
                        if m == "question"
                        else by[name].values()
                    )
                    page[m], info = follow(bank, record, queries, m)
                    info["routed"] = 1
                else:
                    page[m] = record["prior"]
                    rs = page[m]["rows"]
                    info = {
                        "chars": unpack(bank, page[m])[0],
                        "spans": len(rs),
                        "reports": len({r[0] for r in rs}),
                        "removed": 0,
                        "new": 0,
                        "routed": 0,
                    }
                assert info["chars"] <= 32000
                stats_row.update({m + "_" + k: v for k, v in info.items()})
            stats.append(stats_row)
            data[name] = page
        path = out / "pack" / (scope + ".json")
        path.write_text(json.dumps(data, separators=(",", ":")))
        files.append(path)
        print(scope, flush=True)
    assert len(stats) == 2000
    save(out / "paths.csv", stats)
    save(
        out / "seal.csv",
        [
            {"file": str(p.relative_to(out)), "sha256": sha(p)}
            for p in files + [out / "paths.csv"]
        ],
    )


def score(s, notes, budget, out):
    from grade_blend import compare
    from score_bridge import coverage
    from score_space import grade

    grade(
        s,
        notes,
        budget,
        out,
        "path-admission/reopen",
        (*CONTROLS, *ARMS),
        {m: m for m in CONTROLS},
        "chain-gaps",
        ("spans", "reports", "removed", "new", "routed"),
        report=compare,
        unpack_view=unpack,
    )
    coverage(out, ("prior", "direct", *ARMS))


if __name__ == "__main__":
    {"select": select, "score": score}[sys.argv[1]](*map(Path, sys.argv[2:]))
