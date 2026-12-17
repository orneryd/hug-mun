"""Store only numeric hits, elapsed times and rank positions for offline scoring."""
from pathlib import Path
import json
import sys

from experiment import STUDY, pools, previous
from freeze import load, rerank


def freeze(work, source, cache_dir, model):
    data = load(source/"input.json")
    sections = load(source/"sections.json")
    old = load(source/"logits.json")
    recent = load(cache_dir/"scores.json")
    raw = load(work/"rankings.json")
    times = {}
    for line in (work/"search.log").read_text().splitlines():
        if line.startswith("search_ns "):
            _, i, key, elapsed = line.split()
            assert (int(i), key) not in times
            times[int(i), key] = int(elapsed)
    records, jobs, positions, scores = [], [], [], []
    for i, (q, hits, common) in enumerate(zip(data["queries"], raw, previous(work.name), strict=True)):
        keys = sum(sections[q["conv"]], [])
        index = {key: n for n, key in enumerate(keys)}
        positions.append(index)
        channels = ["keyword-40", "porter-keyword-40"]
        assert set(channels) == set(hits)
        record = dict(keyword=[[index[k] for k in hits[ch]] for ch in channels],
                      ns=[times.pop((i, ch)) for ch in channels])
        _, matched = pools(common, record, len(keys))
        cache = old[i]["0"] | recent[i]
        assert all(cache[k] == value for k, value in old[i]["0"].items())
        scores.append({})
        for j in sorted(set(matched[0]) | set(matched[1])):
            key = keys[j]
            if key in cache:
                scores[i][key] = cache[key]
            else:
                jobs.append((i, key, q["question"], data["turns"][key]["text"]))
        record["cached"] = len(scores[i])
        records.append(record)
    assert not times and len(records) == 70
    rerank(jobs, model, scores)
    for index, record, values in zip(positions, records, scores, strict=True):
        record["order"] = [index[k] for k in sorted(values, key=lambda k: (-values[k], k))]
    (work/"scores.json").write_text(json.dumps(scores))
    (STUDY/(work.name+".json")).write_text(json.dumps(records, separators=(",", ":"))+"\n")


if __name__ == "__main__":
    freeze(*map(Path, sys.argv[1:]))
