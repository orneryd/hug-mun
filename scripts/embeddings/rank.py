"""Freeze paired search lists and cross-encoder order before scoring."""

import json
import sys
from itertools import chain
from pathlib import Path

from compare import MODELS, STUDY, pools
from freeze import load, rerank


def main(folder):
    split, lab = folder.name, folder.resolve().parents[1]
    prior = lab / "ordering" / split
    parts = load(prior / "sections.json")
    data = load(prior / "input.json")
    logits = load(prior / "logits.json")
    runs = [load(lab / run / split / "scores.json") for run in ["scoped", "events", "length", "query"]]
    history = load(STUDY.parent / "scoped" / (split + ".json"))
    query = load(STUDY.parent / "query" / (split + ".json"))
    channels = {m: load(folder / m / "hits.json") for m in MODELS}
    assert len(data["queries"]) == 70 and all(len(v) == 70 for v in channels.values())
    records, jobs, scores, indices = [], [], [], []
    for i, q in enumerate(data["queries"]):
        ids = list(chain.from_iterable(parts[q["conv"]]))
        idx = {k: j for j, k in enumerate(ids)}
        indices.append(idx)
        row = {"hits": {m: v[i] for m, v in channels.items()}}
        assert row["hits"]["mini"] == history[i]["raw"][0] + [query[i]["keyword"][-1]], i
        matched = pools(row, len(ids))
        cache = dict(logits[i]["0"])
        for run in runs:
            for key, val in run[i].items():
                assert cache.setdefault(key, val) == val
        known = {}
        for pos in sorted(set().union(*matched.values())):
            key = ids[pos]
            if key in cache:
                known[key] = cache[key]
            else:
                jobs.append((i, key, q["question"], data["turns"][key]["text"]))
        row["cached"] = len(known)
        scores.append(known)
        records.append(row)
    rerank(jobs, lab / "trial/cross", scores)
    for row, idx, vals in zip(records, indices, scores, strict=True):
        row["order"] = [idx[k] for k in sorted(vals, key=lambda k: (-vals[k], k))]
    (folder / "scores.json").write_text(json.dumps(scores))
    with (STUDY / (split + ".json")).open("x") as out:
        print(json.dumps(records, separators=(",", ":")), file=out)
    print(split, "cached", sum(r["cached"] for r in records), "new", len(jobs))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
