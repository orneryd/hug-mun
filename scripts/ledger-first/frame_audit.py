"""Read labels after sealing. Compare against every archived split packet."""

import ast
import gzip
import json
import sys
from collections import Counter
from pathlib import Path

import pyarrow.parquet as pq
from chain_audit import view
from chain_read import fit
from clauses import LIMIT, NOTES, csv_rows
from frame_reader import compare, graphs
from identity_audit import estimate
from measure import files, save, sha, unpack
from provisional_audit import opportunity
from provisional_read import permitted
from reader import digest, load

ARMS = ("event", "participant")


def check_store(key, work, baseline, raw, metrics):
    folder = work / "event" / "stores" / key
    keys = load(folder / "keys.json")
    counts = load(folder / "counts.json")
    assert digest(keys) == counts["keys_sha"]
    manifest = {
        "key": key,
        **{
            k: counts["counts"].get(k, 0)
            for k in (
                "event",
                "measurement",
                "held_numeric",
                "held_action",
                "non_report",
            )
        },
        "keys_sha": digest(keys),
    }
    assert sum(counts["counts"].values()) == int(raw["rows"])
    labels = Counter()
    seen = set()
    with gzip.open(folder / "ledger.jsonl.gz", "rt") as stream:
        for n, line in enumerate(stream, 1):
            p, k = json.loads(line)
            if not k:
                continue
            pos = p["source"]
            assert pos not in seen and keys[pos] == [
                digest(k),
                digest([key, k["subject"]]),
            ]
            seen.add(pos)
            if k["measurement"]:
                metrics[digest([key, pos])] = [p["quote"], k, p["value"]["text"]]
                labels["measurement"] += 1
            else:
                labels["event"] += 1
    assert n == int(raw["rows"]) and set(keys) == seen
    assert all(labels[k] == manifest[k] for k in ("event", "measurement"))
    for index, arm in enumerate(ARMS):
        folder = work / arm / "stores" / key
        seal = load(folder / "sealed.json")
        assert seal["scope"] == key and seal["source"] == raw["hash"]
        assert all(
            v == baseline["counts"][k]
            for k, v in seal["counts"].items()
            if k != "NEXT_MENTION"
        )
        links = len(keys) - len({v[index] for v in keys.values()})
        assert links == seal["counts"].get("NEXT_MENTION", 0)
        manifest.update(
            {
                arm + "_links": links,
                arm + "_graph": seal["graph"],
                arm + "_paths": sha(folder / "paths.json"),
            }
        )
    return keys, manifest


def collect(sample, key, graph, groups, arms):
    direct, neighbors = arms["event"]
    additions = set(neighbors) - set(arms["split"][1])
    for src in direct:
        for dest in permitted(graph, [src], groups) & additions:
            x, y = sorted((src, dest))
            sample[digest([key, x, y])] = [graph[t]["Quote"] for t in (x, y)]


def audit(root, base, chain, alias, prior, work, out):
    def index(name, filename="stores"):
        return {r["key"]: r for r in csv_rows(NOTES / name / (filename + ".csv"))}

    frozen = index("ledger-query", "datasets")
    checks = list(map(index, ("ledger-chain", "ledger-identity", "provisional")))
    old = {
        (r["key"], int(r["index"])): r
        for r in csv_rows(NOTES / "provisional" / "coverage.csv")
        if r["arm"] == "split"
    }
    rows, manifests, reach = [], [], []
    metrics, sample = {}, {}
    src = base / "sources"
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            doc = batch.to_pylist()[0]
            num = int(doc["conversation_id"])
            key = f"{split}-{num:02}"
            raw = frozen[key]
            for store, record in zip((chain, alias, prior), checks, strict=True):
                assert (
                    sha(store / "stores" / key / "paths.json")
                    == record[key]["paths_sha"]
                )
            results = root / "runs" / key / "result.json"
            assert sha(results) == raw["reads_sha"]
            inputs, extra = graphs(key, chain, alias, prior, work)
            assert digest(inputs[-1]) == checks[-1][key]["groups_sha"]
            keys, manifest = check_store(
                key, work, load(prior / "stores" / key / "sealed.json"), raw, metrics
            )
            manifests.append(manifest)
            turns = list(unpack(doc["chat"]))
            texts = load(root / "questions" / (key + ".json"))
            labels = [
                (c, q)
                for c, group in ast.literal_eval(doc["probing_questions"]).items()
                for q in group
            ]
            for i, ((cat, q), text, result) in enumerate(
                zip(labels, texts, load(results), strict=True)
            ):
                assert q["question"] == text
                if (key, i) not in old:
                    continue
                paths, arms = compare(inputs, extra, result["96"], text)
                _, before, _, _ = fit(paths, arms["split"], len, LIMIT)
                control = view("split", paths, before, cat, q, turns)
                match = old.pop((key, i))
                assert all(str(v) == match[k] for k, v in control.items())
                for j, arm in enumerate(ARMS):
                    _, after, _, _ = fit(paths, arms[arm], len, LIMIT)
                    new = view(arm, paths, after, cat, q, turns)
                    assert all(
                        new[k] == control[k] for k in ("status", "groups", "required")
                    )
                    common = {
                        "key": key,
                        "index": i,
                        "task": cat,
                        "primary": int(num > 2),
                    }
                    if arm == "event":
                        collect(
                            sample,
                            key,
                            extra[arm],
                            inputs[-1],
                            {
                                "event": (arms[arm][0], set(after) - set(before)),
                                "split": arms["split"],
                            },
                        )
                    if cat == "event_ordering" and new["status"] == "valid":
                        detail = opportunity(
                            {k: [v[j]] for k, v in keys.items()},
                            arms[arm][0],
                            before,
                            after,
                            q,
                            turns,
                        )
                        assert (
                            detail["control"] == control["hit"]
                            and detail["groups"] == control["groups"]
                        )
                        reach.append({**common, "arm": arm, **detail})
                    rows.append(
                        {
                            **common,
                            "added": len(set(after) - set(before)),
                            "dropped": len(set(before) - set(after)),
                            "control_hit": control["hit"],
                            "control_visible": control["visible"],
                            "control_sha": control["evidence_sha"],
                            **new,
                        }
                    )
    assert not old and len(rows) == 800 and len(manifests) == 100
    for name, table in (
        ("opportunity", reach),
        ("coverage", rows),
        ("stores", manifests),
    ):
        save(out / (name + ".csv"), table)
    review = {}
    for group, pool, limit in (("links", sample, 24), ("metrics", metrics, 12)):
        review[group] = {k: pool[k] for k in sorted(pool)[:limit]}
    (work / "review.json").write_text(json.dumps(review, ensure_ascii=False))
    summary = {"review_pool": {"links": len(sample), "metrics": len(metrics)}}
    for arm in ARMS:
        for name in ("all", "primary"):
            subset = [
                r for r in rows if r["arm"] == arm and (name == "all" or r["primary"])
            ]
            summary[arm + "_" + name] = {
                "questions": len(subset),
                "changed": sum(r["control_sha"] != r["evidence_sha"] for r in subset),
                "ordering": estimate(subset, "hit"),
                "numbers": estimate(subset, "visible"),
            }
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
