"""Character-matched audit of returned graph paths, separate from the local reader."""

import ast
import sys
from pathlib import Path

import pyarrow.parquet as pq
from chain_cross import cross_groups
from chain_reach import reach, tracks
from chain_read import candidates, fit, render
from clause_support import value_flags
from clauses import LIMIT, NOTES, csv_rows
from measure import diagnostic, files, save, sha, unpack
from reader import digest, load


def view(name, paths, chosen, cat, q, turns):
    ids = {f"u{paths[k]['Turn']}" for k in chosen}
    status, n, hit, permissive = diagnostic(cat, q, turns, ids)
    required = visible = ""
    if cat == "knowledge_update" and status == "valid":
        records = [[paths[k][x] for x in ("Turn", "Offset", "Quote")] for k in chosen]
        check = value_flags(q, turns, records, records, records)
        required, visible = check["required"], check["fields"]
    body = render(paths, chosen)
    assert len(body) <= LIMIT
    return {
        "arm": name,
        "status": status,
        "groups": n,
        "hit": hit,
        "upper": permissive,
        "required": required,
        "visible": visible,
        "sources": len(ids),
        "clauses": len(chosen),
        "chars": len(body),
        "evidence_sha": digest(body),
    }


def run(work, root, base, out):
    baseline = {r["key"]: r for r in csv_rows(NOTES / "ledger-query" / "datasets.csv")}
    small = {}
    for folder in (work, work / "cross"):
        for item in load(folder / "blind.json"):
            small[item["name"]] = item
    char_rows = []
    matched_rows = []
    manifests = []
    depth_rows = []
    src = base / "sources"
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            row = batch.to_pylist()[0]
            key = f"{split}-{int(row['conversation_id']):02}"
            folder = work / "stores" / key
            meta = load(folder / "sealed.json")
            paths = load(folder / "paths.json")
            file = root / "runs" / key / "result.json"
            old = baseline.pop(key)
            assert (
                meta["scope"] == key
                and old["hash"] == meta["source"]
                and sha(file) == old["reads_sha"]
            )
            manifests.append(
                dict(
                    key=key,
                    **meta["counts"],
                    unique_read=len(paths),
                    graph_sha=meta["graph"],
                    paths_sha=sha(folder / "paths.json"),
                )
            )
            links = tracks(root / "parsed" / (key + ".jsonl"), old["hash"], paths)
            results = load(file)
            texts = load(root / "questions" / (key + ".json"))
            turns = list(unpack(row["chat"]))
            labels = [
                (cat, q)
                for cat, items in ast.literal_eval(row["probing_questions"]).items()
                for q in items
            ]
            for i, ((cat, q), text, arm) in enumerate(
                zip(labels, texts, results, strict=True)
            ):
                assert text == q["question"]
                if cat not in ("event_ordering", "knowledge_update"):
                    continue
                groups = candidates(paths, arm["96"], text)
                if cat == "event_ordering":
                    depth_rows.extend(
                        dict(key=key, index=i, **r)
                        for r in reach(links, groups[0], q, turns)
                    )
                for name, parts in (
                    ("seeds", groups[:1]),
                    ("chain", groups),
                    ("cross", cross_groups(paths, groups)),
                ):
                    _, chosen, _sizes, _ = fit(paths, parts, len, LIMIT)
                    rec = view(name, paths, chosen, cat, q, turns)
                    char_rows.append(dict(key=key, index=i, task=cat, **rec))
                    case = f"{key}-{i:02}-{name}"
                    if case in small:
                        item = small.pop(case)
                        assert (
                            item["question"] == text
                            and item["measured"] <= item["budget"]
                        )
                        assert item["positions"] == [
                            pos
                            for group, n in zip(parts, item["sizes"], strict=True)
                            for pos in group[:n]
                        ]
                        assert item["evidence"] == render(paths, item["positions"])
                        rec = view(name, paths, item["positions"], cat, q, turns)
                        matched_rows.append(dict(key=key, index=i, task=cat, **rec))
    assert (
        len(char_rows) == 1200
        and len(matched_rows) == 96
        and not small
        and not baseline
    )
    assert len(depth_rows) == 1200
    save(out / "depth.csv", depth_rows)
    save(out / "stores.csv", manifests)
    save(out / "coverage.csv", char_rows)
    save(out / "reader-coverage.csv", matched_rows)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
