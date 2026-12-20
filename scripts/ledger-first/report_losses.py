"""Post hoc attribution on the sealed search, without a new ranking or answer."""

import ast
import sys
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from clauses import csv_rows
from independent_search import fingerprint, texts
from measure import documents, files, group_sources, save, sha, unpack
from reader import load
from span_read import get_graph
from span_score import ordering
from window_pack import matrix


def group_count(groups, ids):
    return sum(any(opts and set(opts) <= ids for opts in g) for g in groups)


def run(s, notes, lab):
    study = notes / "temporal-event-spans"
    for row in csv_rows(study / "extended.csv"):
        assert sha(lab / row["file"]) == row["sha256"]
    views = {r["scope"]: r["sha"] for r in csv_rows(lab / "views.csv")}
    graphs = {r["scope"]: r["sha"] for r in csv_rows(lab / "graphs.csv")}
    frozen = {
        r["name"]: r for r in csv_rows(study / "orders.csv") if r["arm"] == "reserve"
    }
    results = []
    src = s / "beam-full-2026-12-17/sources"
    for level, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            raw = batch.to_pylist()[0]
            scope = f"{level}-{int(raw['conversation_id']):02}"
            turns = list(unpack(raw["chat"]))
            docs = documents(turns)
            bank = get_graph(lab, scope, docs, graphs[scope])
            keys = list(docs)
            vpath = lab / "view" / (scope + ".json")
            assert sha(vpath) == views[scope]
            selected = load(vpath)
            blind = load(s / "beam-m3-2026-12-17/data" / scope / "blind.json")
            with np.load(matrix(s, scope)) as z:
                assert z["digest"].item() == fingerprint(
                    docs, texts(docs, [r["question"] for r in blind])
                )
                a = z["a"]
                sims = a[-20:] @ a[:-20].T
            tasks = ast.literal_eval(raw["probing_questions"])
            for j, (cat, q) in enumerate(
                (cat, q) for cat, qs in tasks.items() for q in qs
            ):
                if cat != "event_ordering":
                    continue
                name = f"{scope}-{j + 1}"
                record = frozen.pop(name)
                initial = blind[j]["ranks"]
                pool = set(
                    list(
                        dict.fromkeys(
                            initial
                            + [
                                keys[i]
                                for i in np.argsort(-sims[j], kind="stable")[:192]
                            ]
                        )
                    )[:192]
                )
                ptr = selected[j]["reserve"][2]
                assert ptr.keys() <= pool
                groups = group_sources(q, turns)
                matched = group_count(groups, set(keys))
                candidate = group_count(groups, pool)
                visible = int(record["hit"])
                assert visible <= candidate <= matched <= len(groups)
                full = ordering(groups, q["rubric"], {k: bank[k] for k in ptr})
                results.append(
                    {
                        "name": name,
                        "groups": len(groups),
                        "unmapped": len(groups) - matched,
                        "outside": matched - candidate,
                        "cut": candidate - visible,
                        "kept": visible,
                        "aligned": int(record["aligned"]),
                        "with_terms": int(record["lexical"]),
                        "terms_if_whole": full["lexical"],
                    }
                )
    assert not frozen and len(results) == 200
    save(lab / "losses.csv", results)
    sums = []
    for level in ("all", "100K", "500K", "1M", "10M"):
        rows = [
            r for r in results if level == "all" or r["name"].startswith(level + "-")
        ]
        sums.append(
            {
                "split": level,
                "n": len(rows),
                **{k: sum(r[k] for r in rows) for k in rows[0] if k != "name"},
                "available": sum(r["outside"] + r["unmapped"] == 0 for r in rows),
                "complete": sum(r["kept"] == r["groups"] for r in rows),
            }
        )
    save(lab / "loss-totals.csv", sums)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
