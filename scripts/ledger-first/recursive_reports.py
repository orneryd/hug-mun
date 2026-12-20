"""Two blind feedback passes over a sealed report sequence. Candidates never set facts."""

import json
import shutil
import sys
from collections import Counter, defaultdict
from math import log
from pathlib import Path

import numpy as np
from clauses import csv_rows
from measure import save, sha
from reader import digest, load
from span_read import bag, get_graph, inputs, ranked, take
from window_pack import matrix

STUDY = "temporal-event-requery"
ARMS = ("hybrid", "reserve", "terms", "neighbors", "centroid", "recursive")
READERS = ("reserve", "recursive")


def ranks(scores):
    return np.argsort(-scores, kind="stable")


def fuse(lists, n):
    values = np.zeros(n)
    for ids in lists:
        values[ids] += 1 / (60 + np.arange(1, len(ids) + 1))
    return ranks(values)


class Index:
    def __init__(self, bank, vectors):
        self.keys = list(bank)
        self.pos = {k: i for i, k in enumerate(self.keys)}
        self.vectors = vectors
        self.words = []
        postings = defaultdict(list)
        for i, spans in enumerate(bank.values()):
            row = {w for x in spans for w in bag(x[2]) if len(w) > 2 and w.isalpha()}
            self.words.append(row)
            for w in row:
                postings[w].append(i)
        n = len(bank)
        self.postings = {
            w: np.array(v) for w, v in postings.items() if 2 <= len(v) <= n / 3
        }

    def feedback(self, seeds):
        n = len(self.keys)
        freq = Counter(w for i in seeds for w in self.words[i] if w in self.postings)
        # Repeated words in several top reports, downweight generic language.
        weights = {
            w: (c - 1) * log((n + 1) / (len(self.postings[w]) + 1))
            for w, c in freq.items()
            if c >= 2
        }
        lexical = np.zeros(n)
        for w in sorted(weights, key=lambda w: (-weights[w], w))[:32]:
            lexical[self.postings[w]] += weights[w]
        near = np.zeros(n)
        for rank, i in enumerate(seeds, 1):
            for j in range(max(0, i - 5), min(n, i + 6)):
                if i != j:
                    near[j] += 1 / ((1 + abs(i - j)) * (4 + rank))
        if self.vectors is None:
            # No dense vectors in the fictional control. No missing turn to retrieve.
            assert n == len(seeds)
            center = np.zeros(n)
        else:
            center = self.vectors @ self.vectors[seeds].mean(axis=0)
        return [ranks(x)[: int((x > 0).sum())] for x in (lexical, near, center)]

    def pools(self, initial, values):
        n = len(self.keys)
        anchor = [self.pos[k] for k in initial]
        assert 0 < len(anchor) == len(set(anchor)) <= 24 and len(values) == n
        dense = ranks(values)

        def keep(order):
            return list(dict.fromkeys(initial + [self.keys[i] for i in order[:192]]))[
                :192
            ]

        result = {"reserve": keep(dense)}
        paths = self.feedback(anchor)
        for arm, path in zip(ARMS[2:5], paths, strict=True):
            result[arm] = keep(fuse([dense, path], n))
        first = fuse([dense, *paths], n)
        follow = [int(i) for i in first if i not in anchor][:12]
        refreshed = self.feedback(anchor[:12] + follow) if follow else paths
        result["recursive"] = keep(fuse([dense, dense, *paths, *refreshed], n))
        return result


def variants(index, bank, q, initial, values, base):
    pools = index.pools(initial, values)
    initial_graph = base["hybrid"][2]
    fixed = [(k, j) for k, v in initial_graph.items() for j in v if bank[k][j][5]]
    union = list(dict.fromkeys(k for seq in pools.values() for k in seq))
    orders, _ = ranked(bank, union, q)
    trial = {"hybrid": base["hybrid"]}
    for arm, keys in pools.items():
        assert (
            len(set(keys)) == len(keys) == min(192, len(bank))
            and keys[: len(initial)] == initial
        )
        text, ptr = take(bank, keys, orders, reserved=fixed)
        assert all(i in ptr[k] for k, i in fixed) and ptr.keys() <= set(keys)
        trial[arm] = [len(text), digest(text), ptr]
    assert trial["reserve"] == base["reserve"]
    return trial, pools


def run(s, notes, prior, lab):
    for r in csv_rows(notes / "temporal-event-spans/extended.csv"):
        assert sha(prior / r["file"]) == r["sha256"]
    if not (lab / "graph").exists():
        shutil.copytree(
            prior / "graph", lab / "graph", ignore=shutil.ignore_patterns("*.log")
        )
    shutil.copyfile(prior / "graphs.csv", lab / "graphs.csv")
    graphs = {r["scope"]: r["sha"] for r in csv_rows(lab / "graphs.csv")}
    earlier = {r["scope"]: r["sha"] for r in csv_rows(prior / "views.csv")}
    for folder in ("view", "pool"):
        (lab / folder).mkdir(exist_ok=True)
    seals = []
    for scope, docs, blind, sims in inputs(s, notes):
        bank = get_graph(lab, scope, docs, graphs.pop(scope))
        with np.load(matrix(s, scope)) as v:
            index = Index(bank, v["a"][:-20])
        original = prior / "view" / (scope + ".json")
        assert sha(original) == earlier.pop(scope)
        contexts = []
        pools = []
        for item, values, base in zip(blind, sims, load(original), strict=True):
            trial, candidates = variants(
                index, bank, item["question"], item["ranks"], values, base
            )
            assert trial["hybrid"][1] == digest(item["evidence"])
            contexts.append(trial)
            pools.append(candidates)
        path = lab / "view" / (scope + ".json")
        pool = lab / "pool" / path.name
        path.write_text(json.dumps(contexts))
        pool.write_text(json.dumps(pools))
        seals.append({"scope": scope, "sha": sha(path), "pool": sha(pool)})
        print(scope, flush=True)
    assert not earlier and set(graphs) == {"fiction"}
    reports = csv_rows(notes / "temporal-agreement/reports.csv")
    docs = {
        "u" + str(i): (i, r["received"], r["text"], "")
        for i, r in enumerate(reports, 1)
    }
    bank = get_graph(lab, "fiction", docs, graphs["fiction"])
    cases = []
    for k, r in zip(docs, reports, strict=True):
        for cut in ("arrival", "final"):
            visible = {
                v: xs
                for v, xs in bank.items()
                if cut == "final" or int(docs[v][1]) <= int(docs[k][1])
            }
            idx = Index(visible, None)
            result = idx.pools(list(visible), np.zeros(len(visible)))
            for arm in ARMS:
                assert result.get(arm, list(visible)) == list(visible)
                old = "hybrid" if arm == "hybrid" else "reserve"
                source = next(
                    x
                    for x in csv_rows(prior / "fiction.csv")
                    if (x["report"], x["cut"], x["arm"]) == (r["id"], cut, old)
                )
                cases.append({**source, "arm": arm})
    save(lab / "fiction.csv", cases)
    save(lab / "views.csv", seals)
    save(
        lab / "extended.csv",
        [
            {"file": f, "sha256": sha(lab / f)}
            for f in ("graphs.csv", "views.csv", "fiction.csv")
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
