"""No extra source is given to a reader. Audit what the current representation allows."""

import ast
import json
import sys
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

import pyarrow.parquet as pq
from action_windows_graph import STUDY
from action_windows_revision import mask
from action_windows_tracks import compare, conflicts, domains, inputs, worlds
from clauses import csv_rows
from dual_pack import sources
from identity_slots_dates import verify
from measure import files, group_sources, save, sha, unpack
from reader import load


def freeze(notes, base, lab):
    verify(notes, lab, "revision-seal.csv", STUDY)
    items, spec, roads, reports = inputs(notes, lab)
    bad = conflicts(items, roads, base, lab)
    for i, r in items.items():
        r["pattern"] = mask(r["pattern"], reports[i]["text"])
    pool = domains(
        items,
        spec["anchors"],
        roads,
        max([a[-1] for a in spec["anchors"]] + [x["received"] for x in items.values()]),
    )
    costs = {
        r["tag_cost"]
        for r in csv_rows(lab / "witnesses.csv")
        if r["policy"] == "visibility"
    }
    assert costs == {"0"}
    cases = []
    for x in worlds(pool, bad, 0):
        cases.append(
            {
                items[i]["id"] + "_" + field: x[i][j]
                for i in items
                for j, field in enumerate(("vehicle", "minute"))
            }
        )
    assert cases
    (lab / "possible.json").write_text(json.dumps(cases, sort_keys=True))
    save(
        lab / "audit-seal.csv",
        [{"file": "possible.json", "sha256": sha(lab / "possible.json")}],
    )
    print(len(cases), "histories")


def distinguish(cases):
    fields = sorted(k for k in cases[0] if len({x[k] for x in cases}) > 1)
    vehicles = sorted(k for k in cases[0] if k.endswith("_vehicle"))
    times = sorted(k for k in cases[0] if k.endswith("_minute"))
    targets = [
        (
            tuple(x[k] for k in vehicles),
            tuple(compare(x[a], x[b]) for a, b in combinations(times, 2)),
        )
        for x in cases
    ]
    for count in range(len(fields) + 1):
        for chosen in combinations(fields, count):
            classes = defaultdict(set)
            for case, value in zip(cases, targets, strict=True):
                classes[tuple(case[k] for k in chosen)].add(value)
            fixed = [
                int(all(len({v[j] for v in group}) == 1 for group in classes.values()))
                for j in (0, 1)
            ]
            yield {
                "fields": " ".join(chosen),
                "n": count,
                "histories": len(cases),
                "classes": len(classes),
                "vehicles": fixed[0],
                "order": fixed[1],
                "both": min(fixed),
            }


def monotone(groups, strict):
    # The earliest viable position leaves every later option available.
    last = 0
    for g in groups:
        options = [int(k[1:]) for o in g for k in o if int(k[1:]) >= last + int(strict)]
        if not options:
            return False
        last = min(options)
    return True


def audit(s, notes, lab):
    verify(notes, lab, "audit-seal.csv", STUDY)
    save(lab / "distinguish.csv", list(distinguish(load(lab / "possible.json"))))
    src = s / "beam-full-2026-12-17/sources"
    counts = defaultdict(Counter)
    lost = []
    checks = []
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            raw = batch.to_pylist()[0]
            scope = f"{split}-{int(raw['conversation_id']):02}"
            turns = list(unpack(raw["chat"]))
            index = defaultdict(list)
            for j, t in enumerate(turns, 1):
                index[t["id"]].append(("u" if t["role"] == "user" else "a") + str(j))
            tasks = [
                (cat, q)
                for cat, group in ast.literal_eval(raw["probing_questions"]).items()
                for q in group
            ]
            for i, (cat, q) in enumerate(tasks, 1):
                status, _ = sources(q.get("source_chat_ids"), index)
                c = counts[cat]
                c[status] += 1
                if cat == "event_ordering":
                    groups = group_sources(q, turns)
                    c["groups"] += len(groups)
                    hits = sum(any(g) for g in groups)
                    c["mapped"] += hits
                    c["complete"] += int(hits == len(groups))
                    aligned = (
                        isinstance(q["rubric"], list)
                        and len(q["rubric"]) == len(groups)
                        and all(isinstance(x, str) for x in q["rubric"])
                    )
                    checks.append(
                        {
                            "name": f"{scope}-{i}",
                            "aligned": int(aligned),
                            "status": status,
                            "groups": len(groups),
                            "complete": int(hits == len(groups)),
                            "strict": int(monotone(groups, True)),
                            "nondecreasing": int(monotone(groups, False)),
                        }
                    )
                    if hits < len(groups):
                        lost.append(
                            {
                                "name": f"{scope}-{i}",
                                "groups": len(groups),
                                "mapped": hits,
                                "status": status,
                            }
                        )
    fields = "valid absent empty missing ambiguous nonuser groups mapped complete"
    assert sum(c[x] for c in counts.values() for x in fields.split()[:6]) == 2000
    save(
        lab / "mapping.csv",
        [
            dict(category=k, **{x: c[x] for x in fields.split()})
            for k, c in sorted(counts.items())
        ],
    )
    save(lab / "unmapped.csv", lost)
    save(lab / "representable.csv", checks)


if __name__ == "__main__":
    {"freeze": freeze, "audit": audit}[sys.argv[1]](*map(Path, sys.argv[2:]))
