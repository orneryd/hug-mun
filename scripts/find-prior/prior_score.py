"""Post-seal audit. A report association is a candidate, never an update by itself."""

import ast
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean

import pyarrow.parquet as pq
from clauses import csv_rows
from dual_pack import sources
from intact_score import paired
from measure import files, save, sha, unpack
from packet import ARMS, apply, bank_for, checks, encode, prior, ranks
from reader import load
from repeated_content import reference, words
from span_read import bag


def pair_targets(raw, index):
    if not isinstance(raw, dict):
        return None
    groups = []
    for name in ("original_info", "updated_info"):
        status, ids = sources({name: raw.get(name)}, index)
        if status != "valid":
            return None
        groups.append(ids)
    if groups[0] & groups[1]:
        return None
    return groups


def pair_hit(keys, groups):
    return int(all(set(keys) & g for g in groups))


def directed(links, groups):
    original, updated = groups
    return int(any(a in updated and b in original for a, b in links))


def score(s, notes, out, locks):
    src = s / "beam-full-2026-12-17/sources"
    graphs, packets = checks(notes)
    seals = {}
    for key in ("seal", "changes"):
        assert sha(locks / (key + ".csv")) == sha(out / (key + ".csv"))
        seals[key] = {r["scope"]: r["sha256"] for r in csv_rows(out / (key + ".csv"))}
    results = []
    coverage = []
    paths = []
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        for block in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            raw = block.to_pylist()[0]
            scope = f"{split}-{int(raw['conversation_id']):02}"
            idx = defaultdict(list)
            for i, t in enumerate(unpack(raw["chat"]), 1):
                idx[t["id"]].append(("u" if t["role"] == "user" else "a") + str(i))
            bank = bank_for(s / "event-spans-v1", scope, graphs[scope])
            old = prior(s, scope, packets)
            for folder, key in (("rank", "seal"), ("changes", "changes")):
                assert sha(out / folder / (scope + ".json")) == seals[key].pop(scope)
            changes = load(out / "changes" / (scope + ".json"))
            tasks = [
                (cat, q)
                for cat, qs in ast.literal_eval(raw["probing_questions"]).items()
                for q in qs
            ]
            alt = load(s / "event-spans-v1/corrected" / scope / "rubrics.json")
            blind = load(s / "beam-m3-2026-12-17/data" / scope / "blind.json")
            for j, ((cat, q), r, b) in enumerate(
                zip(tasks, load(out / "rank" / (scope + ".json")), blind, strict=True),
                1,
            ):
                name = f"{scope}-{j}"
                assert b["question"] == q["question"]
                (other,) = [t for t in alt[cat] if t["question"] == q["question"]]
                labels = q.get("source_chat_ids")
                assert other.get("source_chat_ids") == labels
                status, refs = sources(labels, idx)
                groups = (
                    pair_targets(labels, idx) if cat == "knowledge_update" else None
                )
                paths.append(
                    {
                        "name": name,
                        "category": cat,
                        "pool": len(r["pool"]),
                        "ranked": len(r["Flat"]),
                        "links": len(r["links"]),
                        "joint": int(bool(r["Joint"])),
                        "destination": int(bool(r["Destination"])),
                        "recent": int(bool(r["Recent"])),
                        "checked": r["Checked"],
                        "status": status,
                        "distinct": int(bool(groups)),
                        "changed": int(q["rubric"] != other["rubric"]),
                    }
                )
                original = old[name]["both_pages"]
                if groups:
                    item = {
                        "name": name,
                        "original_count": len(groups[0]),
                        "update_count": len(groups[1]),
                        "chronological": int(
                            any(
                                int(x[1:]) < int(y[1:])
                                for x in groups[0]
                                for y in groups[1]
                            )
                        ),
                        "seed_full_new": int(bool(set(r["seed"]) & groups[1])),
                        "seed_pair": pair_hit(r["seed"], groups),
                        "pool_pair": pair_hit(r["pool"], groups),
                        "link": directed(r["links"], groups),
                        "adjacent": directed(r["adjacent"], groups),
                    }
                    for m in (*ARMS, "Sorted"):
                        if m == "Sorted":
                            keys = (
                                sorted(r["Flat"][:2], key=lambda k: -int(k[1:]))
                                + r["Flat"][2:]
                            )
                        else:
                            keys = ranks(r, m)
                        item[m + "_2"] = pair_hit(keys[:2], groups)
                        item[m + "_6"] = pair_hit(keys[:6], groups)
                        item[m + "_ordered"] = (
                            directed([keys[:2]], groups) if len(keys) > 1 else 0
                        )
                        item[m + "_new"] = int(bool(set(keys[:2]) & groups[1]))
                        item[m + "_first"] = int(bool(set(keys[:1]) & groups[1]))
                        item[m + "_path"] = (
                            int(bool(r[m]))
                            if m not in ("seed", "Flat", "Sorted")
                            else 0
                        )
                    results.append(item)
                if status != "valid":
                    continue
                targets = [
                    (reference(case["rubric"]) - bag(q["question"])) & words(bank, refs)
                    for case in (q, other)
                ]
                case = {
                    "name": name,
                    "category": cat,
                    "orig_n": len(targets[0]),
                    "corr_n": len(targets[1]),
                }
                for m in ("prior", *ARMS):
                    rows = (
                        original if m == "prior" else apply(original, changes[name][m])
                    )
                    body, material = encode(bank, rows)
                    kept = words(material, refs)
                    case[m + "_chars"] = len(body)
                    case[m + "_complete"] = int(refs <= material.keys())
                    case[m + "_orig"] = len(kept & targets[0])
                    case[m + "_corr"] = len(kept & targets[1])
                coverage.append(case)
            print(scope, flush=True)
    assert not any(seals.values()) and len(paths) == 2000 and len(coverage) == 1444
    assert sum(p["changed"] for p in paths) == 3
    updates = [r for r in coverage if r["category"] == "knowledge_update"]
    assert len(updates) == 189 and sum(r["prior_complete"] for r in updates) == 175
    save(out / "paths.csv", paths)
    save(out / "pairs.csv", results)
    save(out / "coverage.csv", coverage)
    summary = []
    for field in ("2", "6", "ordered", "new", "first"):
        for m in (*ARMS, "Sorted"):
            data = {
                r["name"]: (r["Flat_" + field], r[m + "_" + field]) for r in results
            }
            summary.append(
                {
                    "measure": field,
                    "method": m,
                    "baseline": sum(a for a, b in data.values()),
                    "hits": sum(b for a, b in data.values()),
                    **paired(data),
                }
            )
    save(out / "summary.csv", summary)
    suites = []
    for group in ("all", *sorted({r["category"] for r in coverage})):
        subset = [r for r in coverage if group == "all" or r["category"] == group]
        for m in ("prior", *ARMS):
            row = {
                "category": group,
                "arm": m,
                "n": len(subset),
                "complete": sum(r[m + "_complete"] for r in subset),
                "mean_chars": mean(r[m + "_chars"] for r in subset),
            }
            for v in ("orig", "corr"):
                pairs = [
                    (r["prior_" + v], r[m + "_" + v], r[v + "_n"])
                    for r in subset
                    if r[v + "_n"]
                ]
                row[v + "_measurable"] = len(pairs)
                row[v + "_mean"] = mean(b / n for a, b, n in pairs) if pairs else ""
                row[v + "_gains"] = sum(b > a for a, b, n in pairs)
                row[v + "_losses"] = sum(b < a for a, b, n in pairs)
            suites.append(row)
    save(out / "suite.csv", suites)


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
