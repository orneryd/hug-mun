"""Freeze new numeric hit lists and one common reranking per question."""
import json
from pathlib import Path
import sys

from controls import PAIRS
from compare import channels, load_prior
from freeze import load, rerank


def freeze(work, original, model, dest):
    source = load(original/"input.json")
    sections = load(original/"sections.json")
    prior = load_prior(work.name)
    cached = load(original/"logits.json")
    saved = [load(work.resolve().parents[1]/s/work.name/"scores.json") for s in ("scoped", "events")]
    results = [load(work/left/"rankings.json") for left, _ in PAIRS]
    assert all(len(r) == len(prior) == 70 for r in results)
    scored, indices, records, jobs = [], [], [], []
    for i, q in enumerate(source["queries"]):
        ids = sum(sections[q["conv"]], [])
        idx = {key: j for j, key in enumerate(ids)}
        assert len(ids) == len(idx)
        indices.append(idx)
        controls = [[idx[key] for key in r[i][kind]] for r in results
                    for kind in ("keyword-40", "porter-keyword-40")]
        _, _, matched = channels(prior[i], controls, len(ids))
        reuse = dict(cached[i]["0"])
        for run in saved:
            for key, logit in run[i].items():
                assert reuse.setdefault(key, logit) == logit
        scores = {}
        for j in sorted(set().union(*matched)):
            key = ids[j]
            if key in reuse:
                scores[key] = reuse[key]
            else:
                jobs.append((i, key, q["question"], source["turns"][key]["text"]))
        scored.append(scores)
        records.append(dict(controls=controls, cached=len(scores)))
    rerank(jobs, model, scored)
    for row, idx, scores in zip(records, indices, scored, strict=True):
        row["order"] = [idx[key] for key in sorted(scores, key=lambda key: (-scores[key], key))]
    (work/"scores.json").write_text(json.dumps(scored))
    with dest.open("x") as out:
        out.write(json.dumps(records, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    freeze(*map(Path, sys.argv[1:]))
