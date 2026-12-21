"""Seal permutations without opening the scoring keys."""

import json
import sys
from pathlib import Path

import numpy as np
from measure import sha
from reply_score import tables
from span_read import inputs

from search_chain import (
    guided,
    incidence,
    isolate,
    normalize,
    permute,
    propagate,
    ranks,
    vocabulary,
)


def run(s, notes, out):
    earlier = s / "field-observations-v1/final"
    prior = s / "action-rows-v1/replay"
    for root, study, name in [
        (earlier, "field-observations", "fields.jsonl"),
        (prior, "action-rows", "selected.jsonl"),
        (out, "topic-query", "native.jsonl"),
    ]:
        assert (
            sha(root / name) + "  " + name
            in (notes / study / "hashes.txt").read_text().splitlines()
        )
    native = {
        r["scope"]: r
        for r in map(json.loads, (out / "native.jsonl").read_text().splitlines())
    }
    challenges = {
        r["scope"]: r["disputes"]
        for r in map(json.loads, (earlier / "fields.jsonl").read_text().splitlines())
    }
    prior = tables(prior, "selected.jsonl")
    dest = out / "chains"
    dest.mkdir()
    for k, docs, blind, sims in inputs(s, notes):
        rows = native.pop(k)
        ids = list(docs)
        n = len(ids)
        index = {x: i for i, x in enumerate(ids)}
        replies = json.loads(
            (s / "claim-anchors-v1/verified/exchanges" / (k + ".json")).read_text()
        )
        paired = {r["user"]: r for r in replies}
        questions = [q["question"] for q in blind]
        users = [docs[x][2] for x in ids]
        texts = [paired[x]["text"] if x in paired else "" for x in ids]
        replies = [paired[x]["reply"] if x in paired else "" for x in ids]
        pr = prior.pop(k)
        starts = []
        historical = []
        for a, g in zip(pr, rows["answers"], strict=True):
            seq = [index[w[0]] for w in a["window_vote"]]
            assert len(set(seq)) == 48
            historical.append(seq)
            starts.append(seq[:24])
        assert [x for group in rows["episodes"] for x in group] == ids
        episodes = incidence(
            [[index[x] for x in group] for group in rows["episodes"]], n
        )
        near = incidence([[i - 1, i] for i in range(1, n) if not docs[ids[i]][1]], n)
        u, a, links = vocabulary(users, texts, questions)
        original = guided(sims.T)
        channel = np.zeros_like(original)
        for j, g in enumerate(rows["answers"]):
            for x in g["guided"]:
                channel[index[x], j] = 1
        base = normalize(0.8 * original + 0.2 * normalize(channel))
        user = normalize(0.55 * base + 0.45 * normalize(u))
        seed = normalize(0.55 * base + 0.30 * normalize(u) + 0.15 * normalize(a))
        walk = propagate(seed, links, episodes, near)
        arrays = {}
        for name, x in [
            ("dense", original),
            ("user", user),
            ("direct", seed),
            ("walk", walk),
            ("word", isolate(seed, links)),
            ("block", isolate(seed, episodes)),
            ("neighbor", isolate(seed, near)),
            ("step", propagate(seed, links, episodes, near, 1)),
            ("one_block", isolate(seed, episodes, 1)),
        ]:
            arrays[name] = np.stack(
                [permute(p, order) for p, order in zip(starts, ranks(x), strict=True)]
            )
        arrays["prior"] = np.array(historical, dtype=np.int32)
        np.savez(dest / (k + ".npz"), **arrays, ids=ids, replies=replies)
        metadata = {
            "challenges": challenges.pop(k),
            "episodes": rows["episodes"],
            "dates": rows["dates"],
            "claims": rows["claims"],
        }
        (dest / (k + ".json")).write_text(json.dumps(metadata, separators=(",", ":")))
        print(k, n, links.nnz, flush=True)
    assert not native and not challenges and not prior


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
