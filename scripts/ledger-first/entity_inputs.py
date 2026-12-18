"""Construct one entity index per conversation from the frozen, unbatched inputs."""

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from clauses import NOTES, csv_rows
from clock_graph import corpus
from dual_graph import gate
from dual_infer import observations
from event_frames import propose
from measure import documents, files, sha, unpack
from reader import digest, load
from role_graph import project
from role_votes import key, votes


def entities(scope, root, oc, prior, raw):
    groups = load(prior / "stores" / scope / "groups.json")
    with (root / "parsed" / (scope + ".jsonl")).open() as stream:
        for obs, line in zip(observations(scope, root, oc, raw), stream, strict=True):
            if not obs["happened"]:
                continue
            name = propose(scope, json.loads(line), obs["text"])["subject"][
                "text"
            ].casefold()
            if not name:
                continue
            topic = digest([scope, name, groups.get(obs["id"])])
            yield topic, name, obs


def unit(vectors):
    avg = np.mean(vectors, axis=0)
    norm = np.linalg.norm(avg)
    if not norm > 0:
        raise ValueError("invalid centroid")
    return (avg / norm).tolist()


def build(work, root, oc, prior, base, m3):
    from embed_m3 import check, fingerprint, texts
    from prepare import terms

    folder = work / "inputs"
    folder.mkdir(exist_ok=True)
    roles = work / "previous"
    solo = dict(votes(roles, "solo", 1))
    features = {key(x): x for x in load(roles / "solo.json")}
    frozen = {
        r["digest"]: r for r in csv_rows(NOTES / "date-roles" / "predictions.csv")
    }
    for k, label in solo.items():
        r = frozen.pop(digest(k))
        assert (
            label == r["isolated"] and digest(features[k]["input"]) == r["input_hash"]
        )
    assert len(solo) == 1311 and not frozen
    raw = {r["key"]: r for r in csv_rows(NOTES / "ledger-query" / "datasets.csv")}
    decisions = {
        r["digest"]: r["isolated"]
        for r in csv_rows(NOTES / "date-roles" / "decisions.csv")
    }
    hashes = {
        r["scope"]: r["input_hash"]
        for r in csv_rows(NOTES / "two-clocks" / "graphs.csv")
    }
    src = base / "sources"
    with gate("roles") as apply:
        for split, path in files(src / "100K/data.parquet", src, src / "10M"):
            for batch in pq.ParquetFile(path).iter_batches(
                batch_size=1, columns=["conversation_id", "chat"]
            ):
                doc = batch.to_pylist()[0]
                scope = f"{split}-{int(doc['conversation_id']):02}"
                docs = documents(list(unpack(doc["chat"])))
                questions = load(root / "questions" / (scope + ".json"))
                with np.load(m3 / "cache" / (scope + ".npz")) as saved:
                    vectors = saved["a"]
                    assert saved["digest"].item() == fingerprint(
                        docs, texts(docs, questions)
                    )
                    check(vectors, len(docs) + len(questions))
                vector = {v[0]: vectors[i] for i, v in enumerate(docs.values())}
                dated = roles / "previous" / "dates" / (scope + ".json")
                assert sha(dated) == hashes[scope]
                claims, why = project(
                    load(dated)["rows"], features, solo, "isolated", apply
                )
                for pos, decision in why.items():
                    assert decisions.pop(digest([scope, pos])) == decision
                data = corpus(scope, claims)
                items = {}
                events = defaultdict(list)
                topics = {}
                for topic, name, x in entities(scope, root, oc, prior, raw.pop(scope)):
                    items.setdefault(
                        topic,
                        {"id": topic, "text": terms(name) or name, "turns": set()},
                    )["turns"].add(x["turn"])
                    topics[x["id"]] = topic
                    events[x["turn"]].append(
                        {
                            "offset": x["start"],
                            "stop": x["stop"],
                            "quote": x["text"],
                            "occurred": topic,
                        }
                    )
                assert all(topics[r["id"]] == r["topic"] for r in claims)
                data["messages"] = [
                    {"turn": t, "events": group} for t, group in events.items()
                ]
                data["entities"] = []
                for topic, item in sorted(items.items()):
                    turns = sorted(item.pop("turns"))
                    item["vec"] = unit([vector[t] for t in turns])
                    data["entities"].append(item)
                data["queries"] = [
                    {"text": terms(s) or "empty", "vec": v.tolist()}
                    for s, v in zip(questions, vectors[len(docs) :], strict=True)
                ]
                assert len(data["queries"]) == 20 and items
                (folder / (scope + ".json")).write_text(
                    json.dumps(data, separators=(",", ":"))
                )
                print(scope, len(items), len(topics), len(claims), flush=True)
    assert not decisions and not raw


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
