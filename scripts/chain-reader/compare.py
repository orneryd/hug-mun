"""Exploratory controls. Historical pool size is used only for matched evaluation."""

import ast
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from dialogue_pack import chats
from dual_pack import flatten, sources
from measure import save, sha
from reply_score import tables

from grade_chain import depth, quantile

BROAD = re.compile(
    r"\b(?:all|each|every|various|different|enumerate|list|summari[sz]\w*|summary|overview|chronolog\w*|sequence|order|timeline|steps|progression|throughout|across|history|events|activities|stages|over time)\b",
    re.IGNORECASE,
)
EXTRA = ("dense", "direct", "walk", "word", "block", "neighbor", "step", "one_block")


def rows(s, notes, out):
    prior = s / "topic-query-v1/cost"
    assert (
        sha(prior / "ranked.jsonl") + "  ranked.jsonl"
        in (notes / "topic-query/hashes.txt").read_text().splitlines()
    )
    wide = tables(prior, "ranked.jsonl")
    history = tables(s / "claim-anchors-v1/verified", "exchanges.jsonl")
    for k, turns, labels in chats(s, True):
        index = defaultdict(list)
        for j, t in enumerate(turns, 1):
            index[t["id"]].append(t["role"][0] + str(j))
        with np.load(out / "chains" / (k + ".npz")) as f:
            users = f["ids"].tolist()
            pair = f["replies"].tolist()
            seq = {a: f[a] for a in EXTRA}
        n = len(users)
        back = {
            src: i
            for i, p in enumerate(zip(users, pair, strict=True))
            for src in p
            if src
        }
        assert len(back) == len(turns)
        singles = np.where(np.array(pair) == "")[0]
        qs = [q for section in ast.literal_eval(labels).values() for q in section]
        for j, (q, h, w) in enumerate(
            zip(qs, history.pop(k), wide.pop(k), strict=True)
        ):
            status, _ = sources(q.get("source_chat_ids"), index)
            if status not in ("valid", "nonuser"):
                continue
            targets = {index[x][0] for x in flatten(q["source_chat_ids"])}
            refs = [back[x] for x in targets]
            old = set(h["back"] + w["wide"]["original"] + w["follow"]["smooth"])
            count = len({back[x] for x in old})
            partial = sum(
                bool(a) and ((u in old) != (a in old))
                for u, a in zip(users, pair, strict=True)
            )
            assert partial == 0
            result = {}
            for name, arr in seq.items():
                inv = np.empty(n, dtype=int)
                inv[arr[j]] = np.arange(1, n + 1)
                result[name] = (inv[refs], inv[singles])
            yield (
                k,
                j,
                n,
                bool(BROAD.search(q["question"])),
                count,
                len(old),
                len(targets & old),
                len(targets),
                result,
            )


def run(s, notes, out):
    records = list(rows(s, notes, out))
    scores = defaultdict(Counter)
    pooled = defaultdict(list)
    for k, _, n, broad, *_, result in records:
        level, num = k.split("-")
        for f in range(5):
            if int(num) % 5 != f:
                pooled[level, f, broad].append(max(result["walk"][0]) / n)
    threshold = {key: quantile(xs) for key, xs in pooled.items()}
    assert len(threshold) == 40

    def record(mode, arm, size, hits):
        scores[mode, arm].update(
            questions=1,
            complete=int(hits == need),
            present=hits,
            cited=need,
            read=size,
            extra=size - hits,
            full=int(size == total),
        )

    for k, j, n, broad, budget, cost, old, need, result in records:
        total = n * 2 - len(result["walk"][1])
        level, num = k.split("-")
        record("wide", "historical", cost, old)
        for arm, (positions, singles) in result.items():
            for label, cap in [("fixed", min(n, 96)), ("wide", budget)]:
                size = int(2 * cap - (singles <= cap).sum())
                record(label, arm, size, int((positions <= cap).sum()))
        positions, singles = result["walk"]
        policies = {"by_request": depth(n, threshold[level, int(num) % 5, broad])}
        for cap in (96, 192, 384, 768, 1536):
            policies[f"fixed_{cap}"] = min(n, cap)
            policies[f"variable_{cap}"] = min(n, cap * (4 if broad else 1))
        for cap in (384, 768):
            end = policies[f"variable_{cap}"]
            bucket = "partial" if end < n else "full"
            record(f"{bucket}_{cap}", "historical", cost, old)
            for name in EXTRA:
                ranks, unpaired = result[name]
                record(
                    f"{bucket}_{cap}",
                    name,
                    int(2 * end - (unpaired <= end).sum()),
                    int((ranks <= end).sum()),
                )
        for policy, cap in policies.items():
            size = int(2 * cap - (singles <= cap).sum())
            for group in ("adaptive", "broad" if broad else "other"):
                record(group, policy, size, int((positions <= cap).sum()))
    assert scores["wide", "historical"]["complete"] == 1617
    save(
        out / "compare.csv", [dict(mode=m, arm=a, **c) for (m, a), c in scores.items()]
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
