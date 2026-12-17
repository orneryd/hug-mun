"""Verify every feedback source and score new pairs without reading reference labels."""

import json
import sys
from itertools import chain
from pathlib import Path

from transfer import HERE, MODELS, OUTPUT, STUDY, merge

sys.path.insert(0, str(HERE.parent / "query"))
from compare import SPLITS
from freeze import load, rerank
from questions import generate


def freeze(lab, split, sensitivity=False):
    source = lab / "ordering" / split
    prior = lab / "embeddings" / split
    data = load(source / "input.json")
    sections = load(source / "sections.json")
    stems = load(source / "stem.json")["turns"]
    ids = {k: list(chain.from_iterable(v)) for k, v in sections.items()}
    docs = {k: [set(stems[i]["text"].split()) for i in seq] for k, seq in ids.items()}
    questions = data["queries"]
    records = load(STUDY / (split + ".json"))
    stop = set(load(source.parent / "stop.json"))
    assert len(records) == len(questions) == 70
    for m in MODELS:
        vectors = [r["hits"][m][2][:5] for r in records]
        generated = generate(questions, stop, docs, vectors)
        requests = load(prior / m / "feedback.json")
        results = load(prior / m / "feedback/rankings.json")
        for q, r, (_, arms, _), req, hits in zip(
            questions, records, generated, requests, results, strict=True
        ):
            scope = q["conv"]
            assert req["scope"] == scope and req["depth"] == 40
            assert req["stem"] == req["kw"] == " ".join(arms[-1])
            assert [ids[scope][p] for p in r["hits"][m][3]] == hits["porter-keyword-40"]

    cache = load(prior / "scores.json")
    jobs, values, table = [], [], []
    for i, (q, r, old) in enumerate(zip(questions, records, cache, strict=True)):
        seq = ids[q["conv"]]
        index = {k: j for j, k in enumerate(seq)}
        assert len(seq) == len(index)
        assert [index[k] for k in sorted(old, key=lambda k: (-old[k], k))] == r["order"]
        _, arms = merge(r, len(seq), sensitivity)
        known = {}
        for p in sorted(set().union(*arms.values())):
            k = seq[p]
            if k in old:
                known[k] = old[k]
            else:
                jobs.append((i, k, q["question"], data["turns"][k]["text"]))
        values.append(known)
        table.append({"cached": len(known)})
    if jobs:
        rerank(jobs, lab / "trial/cross", values)
    for q, row, scores in zip(questions, table, values, strict=True):
        index = {k: j for j, k in enumerate(ids[q["conv"]])}
        row["order"] = [index[k] for k in sorted(scores, key=lambda k: (-scores[k], k))]
    prefix = "check-" if sensitivity else ""
    with (OUTPUT / (prefix + split + ".json")).open("x") as out:
        print(json.dumps(table, separators=(",", ":")), file=out)
    print(
        split,
        "verified",
        len(MODELS) * len(records),
        "cached",
        sum(r["cached"] for r in table),
        "new",
        len(jobs),
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    for split in SPLITS:
        freeze(Path(sys.argv[1]), split, "--sensitivity" in sys.argv[2:])
