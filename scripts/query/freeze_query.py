"""Convert scoped hits to positions and freeze the order without loading references."""
import base64
import json
from pathlib import Path
import sys

from questions import ARMS, previous
from experiment import interleave
from freeze import load, rerank


def pool_lists(common, keywords, size):
    hybrid, _, vector = common["raw"][0]
    if len(keywords) != len(ARMS):
        raise ValueError("missing variants")
    for row in [hybrid, vector, *keywords]:
        if (len(row) > 40 or len(row) != len(set(row))
                or any(type(p) is not int or not 0 <= p < size for p in row)):
            raise ValueError("invalid hit")
    raw = [interleave([hybrid, words, vector]) for words in keywords]
    k = min(map(len, raw))
    return raw, [r[:k] for r in raw]


def masks(documents, variants, extra):
    base, short, stop, all_words = [set(words) for words in variants[:4]]
    short -= base
    stop -= base
    tests = [base, short, stop, all_words-base-short-stop, set(extra)]
    flags = bytes(sum(1 << i for i, terms in enumerate(tests) if terms & doc) for doc in documents)
    return base64.b64encode(flags).decode("ascii")


def freeze(work, lab, dest):
    name = work.name
    original = lab/"ordering"/name
    source = load(original/"input.json")
    sections = load(original/"sections.json")
    docs = {it["id"]: set(it["text"].split()) for it in load(work/"request.json")["items"]}
    prior = previous(name)
    params = load(work/"queries.json")
    cache = load(original/"logits.json")
    saved = [load(lab/s/name/"scores.json") for s in ("scoped", "events", "length")]
    hits = load(work/"rankings.json")
    assert len(hits) == 560 and len(source["queries"]) == len(prior) == len(params) == 70
    records, jobs, scores, indices = [], [], [], []
    for i, (q, meta, common) in enumerate(zip(source["queries"], params, prior, strict=True)):
        ids = sum(sections[q["conv"]], [])
        idx = {key: j for j, key in enumerate(ids)}
        assert len(idx) == len(ids)
        indices.append(idx)
        block = [hits[i*8+(j-i)%8] for j in range(8)]
        keys = [[idx[k] for k in row["keyword-40"]] for row in block]
        repeats = [row["keyword-40"] == row["porter-keyword-40"] for row in block]
        _, matched = pool_lists(common, keys, len(ids))
        reuse = dict(cache[i]["0"])
        for run in saved:
            for key, value in run[i].items():
                assert reuse.setdefault(key, value) == value
        known = {}
        for j in sorted(set().union(*matched)):
            key = ids[j]
            if key in reuse:
                known[key] = reuse[key]
            else:
                jobs.append((i, key, q["question"], source["turns"][key]["text"]))
        scores.append(known)
        terms = meta["arms"]
        records.append(dict(keyword=keys, same=repeats, cached=len(known), requested=meta["count"],
                            lengths=list(map(len, terms)), changed=[v != terms[0] for v in terms],
                            flags=masks([docs[k] for k in ids], terms, meta["extra"])))
    rerank(jobs, lab/"trial/cross", scores)
    for row, idx, values in zip(records, indices, scores, strict=True):
        row["order"] = [idx[k] for k in sorted(values, key=lambda k: (-values[k], k))]
    (work/"scores.json").write_text(json.dumps(scores))
    with dest.open("x") as out:
        out.write(json.dumps(records, separators=(",", ":"))+"\n")


if __name__ == "__main__":
    freeze(*map(Path, sys.argv[1:]))
