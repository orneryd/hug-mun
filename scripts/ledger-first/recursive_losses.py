"""Where did each ordering citation enter or leave the sealed retrieval?"""

import ast
import sys
from pathlib import Path

import pyarrow.parquet as pq
from clauses import csv_rows
from measure import files, group_sources, save, sha, unpack
from reader import load
from recursive_reports import ARMS, STUDY
from report_losses import group_count


def run(s, notes, lab):
    for r in csv_rows(notes / STUDY / "extended.csv"):
        assert sha(lab / r["file"]) == r["sha256"]
    views = {r["scope"]: r for r in csv_rows(lab / "views.csv")}
    frozen = {(r["name"], r["arm"]): r for r in csv_rows(lab / "orders.csv")}
    src = s / "beam-full-2026-12-17/sources"
    results = []
    for level, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            raw = batch.to_pylist()[0]
            scope = f"{level}-{int(raw['conversation_id']):02}"
            turns = list(unpack(raw["chat"]))
            path_pool = lab / "pool" / (scope + ".json")
            assert sha(path_pool) == views.pop(scope)["pool"]
            pools = load(path_pool)
            tasks = ast.literal_eval(raw["probing_questions"])
            for j, (cat, q) in enumerate((c, q) for c, qs in tasks.items() for q in qs):
                if cat != "event_ordering":
                    continue
                name = f"{scope}-{j + 1}"
                groups = group_sources(q, turns)
                hit = {}
                for arm in ARMS[1:]:
                    r = frozen[name, arm]
                    available = group_count(groups, set(pools[j][arm]))
                    kept = int(r["hit"])
                    assert kept <= available <= len(groups)
                    hit[arm] = available, kept
                before = hit["reserve"][1]
                for arm, (available, kept) in hit.items():
                    results.append(
                        {
                            "name": name,
                            "arm": arm,
                            "groups": len(groups),
                            "available": available,
                            "unavailable": len(groups) - available,
                            "cut": available - kept,
                            "kept": kept,
                            "complete_pool": int(available == len(groups)),
                            "complete": int(kept == len(groups)),
                            "lost_in_pool": int(
                                before == len(groups) and available < len(groups)
                            ),
                            "lost_in_pack": int(
                                before == available == len(groups)
                                and kept < len(groups)
                            ),
                        }
                    )
    assert not views and len(results) == 1000
    save(lab / "losses.csv", results)
    totals = []
    for split in ("all", "100K", "500K", "1M", "10M"):
        for arm in ARMS[1:]:
            rows = [
                r
                for r in results
                if r["arm"] == arm
                and (split == "all" or r["name"].startswith(split + "-"))
            ]
            totals.append(
                {
                    "split": split,
                    "arm": arm,
                    "n": len(rows),
                    **{
                        k: sum(r[k] for r in rows)
                        for k in rows[0]
                        if k not in ("name", "arm")
                    },
                }
            )
    save(lab / "loss-totals.csv", totals)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
