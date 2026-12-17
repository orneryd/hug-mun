"""Offline replay and audit. No labels or reference text reach ingestion."""

import ast
import gzip
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pyarrow.parquet as pq
from chain_audit import view
from chain_read import fit
from clauses import LIMIT, NOTES, csv_rows
from identity_audit import estimate
from measure import files, save, sha, unpack
from occurrence_read import candidates, sources
from reader import digest, load

ARMS = ("intent", "occur", "outcome", "full")


def inspect(root, work, out):
    pool = defaultdict(dict)
    rows = []
    for folder in sorted((work / "occur" / "stores").iterdir()):
        scope = folder.name
        hist = Counter()
        with (
            gzip.open(folder / "events.jsonl.gz", "rt") as f,
            (root / "parsed" / (scope + ".jsonl")).open() as records,
        ):
            for i, (line, raw) in enumerate(zip(f, records, strict=True), 1):
                entry, d = json.loads(line)
                assert entry["recorded"] == i and not entry["proposed"]
                c = entry["cues"]
                hist["intent_" + c["intent"]] += 1
                for k, v in d.items():
                    hist[k + "_" + v] += 1
                if d["occurrence"] != "happened":
                    assert d["outcome"] == d["impact"] == "unknown"
                    continue
                if c["attempted"]:
                    hist["attempts"] += 1
                    hist["failed_attempts"] += int(d["outcome"] == "failure")
                if d["outcome"] == "unknown" and d["impact"] == "unknown":
                    continue
                rec = json.loads(raw)
                assert entry["source"] == "e" + rec["key"]
                h = digest([scope, entry["source"]])
                for group in (d["outcome"], d["impact"]):
                    if group != "unknown":
                        pool[group][h] = (scope, rec["src"], rec["start"], rec["stop"])
        counts = load(folder / "counts.json")
        assert all(counts.get(k, 0) == v for k, v in hist.items())
        rows.append(
            {
                "key": scope,
                "spans": i,
                **counts,
                "tracks_sha": sha(folder / "tracks.json"),
                "signals_sha": sha(folder / "signals.json"),
            }
        )
    assert len(rows) == 100
    all_fields = sorted(set().union(*(row.keys() for row in rows)) - {"key"})
    save(
        out / "ingest.csv",
        [{"key": r["key"], **{k: r.get(k, 0) for k in all_fields}} for r in rows],
    )
    review = {}
    for group, options in sorted(pool.items()):
        review[group] = {}
        for h in sorted(options)[:8]:
            scope, t, a, b = options[h]
            review[group][h] = dict(load(root / "inputs" / (scope + ".json")))[t][a:b]
    (work / "sample.json").write_text(json.dumps(review, ensure_ascii=False))


def score(root, base, chain, alias, prior, frames, work, out):
    def index(study, table="stores"):
        return {r["key"]: r for r in csv_rows(NOTES / study / (table + ".csv"))}

    controls = {
        (r["key"], int(r["index"])): r
        for r in csv_rows(NOTES / "event-frames" / "coverage.csv")
        if r["arm"] == "event"
    }
    prior_stores = index("event-frames")
    fixed = index("ledger-query", "datasets")
    reader = {case["name"]: case for case in load(work / "blind.json")}
    rows, packets, stores = [], [], []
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
                sha(frames / "event" / "stores" / key / "paths.json")
                == original["event_paths"]
            )
            prior_keys = load(frames / "event" / "stores" / key / "keys.json")
            assert digest(prior_keys) == original["keys_sha"]
            tracks = load(work / "occur" / "stores" / key / "tracks.json")
            meta = {"key": key}
            for arm in ("intent", "occur"):
                folder = work / arm / "stores" / key
                seal = load(folder / "sealed.json")
                assert seal["scope"] == key and seal["source"] == fixed[key]["hash"]
                keys = [v[0] for v in tracks.values() if arm == "intent" or v[1]]
                links = len(keys) - len(set(keys))
                assert links == seal["counts"].get("NEXT_MENTION", 0)
                meta.update(
                    {
                        arm + "_links": links,
                        arm + "_graph": seal["graph"],
                        arm + "_paths": sha(folder / "paths.json"),
                    }
                )
            stores.append(meta)
            result = root / "runs" / key / "result.json"
            assert sha(result) == fixed[key]["reads_sha"]
            graphs = sources(key, work, chain, alias, prior, frames, intent=True)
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
                paths, arms = candidates(*graphs, hits["96"], text)
                _, before, _, _ = fit(paths, arms["event"], len, LIMIT)
                baseline = view("event", paths, before, cat, q, turns)
                ref = controls.pop((key, i))
                assert all(str(v) == ref[k] for k, v in baseline.items())
                last = baseline["evidence_sha"]
                for arm in ARMS:
                    _, after, _, _ = fit(paths, arms[arm], len, LIMIT)
                    new = view(arm, paths, after, cat, q, turns)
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
                            "changed_step": int(new["evidence_sha"] != last),
                            **new,
                        }
                    )
                    last = new["evidence_sha"]
                if n <= 2:
                    for arm in ("event", "full"):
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
        and len(rows) == 1600
        and len(stores) == 100
        and len(packets) == 64
    )
    save(out / "stores.csv", stores)
    save(out / "coverage.csv", rows)
    save(out / "reader-coverage.csv", packets)
    stats = {}
    for arm in ARMS:
        for group in ("primary", "all"):
            sub = [
                r for r in rows if r["arm"] == arm and (group == "all" or r["primary"])
            ]
            stats[arm + "_" + group] = {
                "count": len(sub),
                "changed": sum(r["evidence_sha"] != r["control_sha"] for r in sub),
                "changed_step": sum(r["changed_step"] for r in sub),
                "ordering": estimate(sub, "hit"),
                "numbers": estimate(sub, "visible"),
            }
    (out / "summary.json").write_text(json.dumps(stats, indent=2) + "\n")


if __name__ == "__main__":
    (inspect if sys.argv[1] == "inspect" else score)(*map(Path, sys.argv[2:]))
