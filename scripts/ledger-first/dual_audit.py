"""Offline replay and audit. No labels or reference text reach ingestion."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pyarrow.parquet as pq
from chain_audit import view
from chain_read import fit
from clauses import LIMIT, NOTES, csv_rows
from dual_graph import KINDS
from dual_history import expand, prior_quotes
from dual_read import ARMS, choose, inputs
from dual_support import adjacent, bind, sensitivity
from identity_audit import estimate
from measure import files, group_sources, save, sha, unpack
from reader import digest, load

ALL = (*ARMS, "history", "cued", "support")


def review(work):
    groups = defaultdict(dict)
    for f in sorted((work / "pairs").glob("*.json")):
        pairs = load(f)["items"]
        links = load(work / "db" / "stores" / f.stem / "links.json")
        for p, r in zip(pairs, links, strict=True):
            assert p["id"] == r["id"] and p["vote"] == r["vote"]
            if r["vote"] != "N":
                groups["accepted" if r["linked"] != "N" else "rejected"][r["id"]] = [
                    p["a"]["text"],
                    p["b"]["text"],
                    r["vote"],
                ]
    sample = {group: {k: d[k] for k in sorted(d)[:8]} for group, d in groups.items()}
    (work / "review.json").write_text(json.dumps(sample))


def score(root, base, chain, alias, prior, frames, oc, work, out):
    def index(study, table="stores"):
        return {r["key"]: r for r in csv_rows(NOTES / study / (table + ".csv"))}

    review(work)
    gains = []
    unique = []
    controls = {
        (r["key"], int(r["index"])): r
        for r in csv_rows(NOTES / "occurrence" / "coverage.csv")
        if r["arm"] == "full"
    }
    prior_stores = index("occurrence")
    fixed = index("ledger-query", "datasets")
    reader = {
        case["name"]: case
        for arm in ("dual", "linked")
        for case in load(work / arm / "blind.json")
    }
    rows, packets, stores = [], [], []
    proposals = []
    src = base / "sources"
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            doc = batch.to_pylist()[0]
            n = int(doc["conversation_id"])
            key = f"{split}-{n:02}"
            original = prior_stores[key]
            assert (
                sha(oc / "occur" / "stores" / key / "paths.json")
                == original["occur_paths"]
            )
            folder = work / "db" / "stores" / key
            seal = load(folder / "sealed.json")
            assert seal["scope"] == key and seal["source"] == fixed[key]["hash"]
            counts = seal["counts"]
            assert counts.get("NEXT_OCCURRED", 0) == int(original["occur_links"])
            links = load(folder / "links.json")
            batch = load(work / "pairs" / (key + ".json"))
            assert len(links) == min(batch["pool"], 8)
            typed = Counter(KINDS[x["linked"]] for x in links if x["linked"] != "N")
            assert all(typed[k] == counts.get(k, 0) for k in KINDS.values())
            proposals.extend({"key": key, **x} for x in links)
            graphs = inputs(key, work, chain, alias, prior, frames, oc)
            spans = adjacent(root, key)
            earlier, usable = prior_quotes(key, root, oc, graphs[0][-1])
            stores.append(
                {
                    "key": key,
                    "pool": batch["pool"],
                    "pairs": len(links),
                    "talk": counts.get("NEXT_MENTION", 0),
                    "occur": counts.get("NEXT_OCCURRED", 0),
                    "links": sum(typed.values()),
                    "graph": seal["graph"],
                    "paths": sha(folder / "paths.json"),
                    "history": len(earlier),
                    "allowed": len(usable),
                    "cued": sum(x[1] for x in usable.values()),
                    "history_sha": digest(earlier),
                }
            )
            print(key, flush=True)
            result = root / "runs" / key / "result.json"
            assert sha(result) == fixed[key]["reads_sha"]

            labels = [
                (cat, q)
                for cat, bucket in ast.literal_eval(doc["probing_questions"]).items()
                for q in bucket
            ]
            turns = list(unpack(doc["chat"]))
            for i, ((cat, q), hits, text) in enumerate(
                zip(
                    labels,
                    load(result),
                    load(root / "questions" / (key + ".json")),
                    strict=True,
                )
            ):
                assert q["question"] == text
                if (key, i) not in controls:
                    continue

                def follow(arms, paths, rank, links=usable, quotes=spans):
                    expand(arms, paths, links, quotes, rank)

                paths, arms = choose(graphs, hits["96"], text, follow)
                bind(arms, paths, spans)
                _, before, _, _ = fit(paths, arms["full"], len, LIMIT)
                baseline = view("full", paths, before, cat, q, turns)
                ref = controls.pop((key, i))
                assert all(str(v) == ref[k] for k, v in baseline.items())
                _, dual, _, _ = fit(paths, arms["dual"], len, LIMIT)
                dual_sha = view("dual", paths, dual, cat, q, turns)["evidence_sha"]
                for arm in ALL:
                    _, after, _, _ = fit(paths, arms[arm], len, LIMIT)
                    new = view(arm, paths, after, cat, q, turns)
                    if (
                        cat == "event_ordering"
                        and new["status"] == "valid"
                        and arm in ("dual", "history", "support")
                    ):
                        total, hit = sensitivity(q, turns, paths, after)
                        original = sensitivity(q, turns, paths, before)
                        assert total == original[0]
                        unique.append(
                            {
                                "key": key,
                                "index": i,
                                "arm": arm,
                                "primary": int(n > 2),
                                "raw": new["groups"],
                                "groups": total,
                                "control_hit": original[1],
                                "hit": hit,
                            }
                        )
                    if arm == "support":
                        for gain in reversed(gains):
                            if gain[:2] != [key, i]:
                                break
                            selected = {paths[pos]["Turn"] for pos in gain[4]}
                            gain.append(
                                {
                                    pos: paths[pos]["Quote"]
                                    for pos in after
                                    if paths[pos]["Turn"] in selected
                                }
                            )
                    if (
                        arm == "history"
                        and cat == "event_ordering"
                        and new["status"] == "valid"
                    ):
                        seen = {f"u{paths[k]['Turn']}" for k in dual}
                        for j, choices in enumerate(group_sources(q, turns)):
                            eligible = {x[0] for x in choices if x}
                            if seen & eligible:
                                continue
                            found = {
                                k: paths[k]["Quote"]
                                for k in after
                                if f"u{paths[k]['Turn']}" in eligible
                            }
                            if found:
                                gains.append([key, i, j, text, found])
                    assert all(
                        new[k] == baseline[k] for k in ("groups", "status", "required")
                    )
                    rows.append(
                        {
                            "key": key,
                            "index": i,
                            "task": cat,
                            "primary": int(n > 2),
                            "control_sha": baseline["evidence_sha"],
                            "control_hit": baseline["hit"],
                            "control_visible": baseline["visible"],
                            "changed_vs_dual": int(new["evidence_sha"] != dual_sha),
                            "added": len(set(arms[arm][1]) - set(arms["dual"][1])),
                            "included": len(set(after) - set(dual)),
                            "displaced": len(set(dual) - set(after)),
                            **new,
                        }
                    )

                if n <= 2:
                    for arm in ("full", "dual", "linked"):
                        name = f"{key}-{i:02}-{arm}"
                        case = reader.pop(name)
                        obs = view(arm, paths, case["positions"], cat, q, turns)
                        assert (
                            obs["evidence_sha"] == digest(case["evidence"])
                            and case["question"] == text
                        )
                        packets.append({"name": name, **obs})
    assert (
        not controls
        and not reader
        and len(rows) == 2800
        and len(stores) == 100
        and len(packets) == 96
    )
    (work / "gains.json").write_text(json.dumps(gains))
    save(out / "proposals.csv", proposals)
    save(out / "stores.csv", stores)
    save(out / "unique.csv", unique)
    save(out / "coverage.csv", rows)
    save(out / "reader-coverage.csv", packets)
    stats = {}
    for arm in ALL:
        for group in ("primary", "all"):
            sub = [
                r for r in rows if r["arm"] == arm and (group == "all" or r["primary"])
            ]
            stats[arm + "_" + group] = {
                "count": len(sub),
                "changed": sum(r["evidence_sha"] != r["control_sha"] for r in sub),
                "changed_vs_dual": sum(r["changed_vs_dual"] for r in sub),
                "eligible": sum(r["added"] > 0 for r in sub),
                **{
                    k: sum(r[k] for r in sub)
                    for k in ("added", "included", "displaced")
                },
                "ordering": estimate(sub, "hit"),
                "numbers": estimate(sub, "visible"),
            }
    index = {(r["key"], r["index"]): r for r in rows if r["arm"] == "dual"}
    for arm in ALL[1:]:
        for group in ("primary", "all"):
            sample = []
            for r in rows:
                if r["arm"] == arm and (group == "all" or r["primary"]):
                    ref = index[r["key"], r["index"]]
                    sample.append(
                        {
                            **r,
                            "control_hit": ref["hit"],
                            "control_visible": ref["visible"],
                        }
                    )
            block = stats[arm + "_" + group]
            block["ordering_vs_dual"] = estimate(sample, "hit")
            block["numbers_vs_dual"] = estimate(sample, "visible")
    (out / "summary.json").write_text(json.dumps(stats, indent=2) + "\n")


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
