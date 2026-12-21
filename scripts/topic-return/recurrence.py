"""Index speaker-specific term frequencies and link repeated mentions across turns."""

import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from build import GENERIC
from discover import graph
from identity_slots_dates import verify
from independent_search import terms
from measure import save, sha
from reader import load
from span_read import inputs
from window_pack import matrix


def ranked(a):
    return np.argsort(-a, kind="stable").tolist()


def voting(scores):
    out = np.zeros(len(scores))
    order = np.argsort(-scores, kind="stable")
    hits = order[scores[order] > 0]
    out[hits] = 1 / (61 + np.arange(len(hits)))
    return out


class Index:
    def __init__(self, pairs):
        self.post = defaultdict(list)
        self.bags = []
        self.size = len(pairs)
        # Keep roles separate. Length correction on the reply side prevents a
        # long explanation from automatically outranking a brief user statement.
        for i, (user, reply) in enumerate(pairs):
            a, b = terms(user), terms(reply)
            self.bags.append(a.keys() | b.keys())
            x = 0.25 + 0.75 * sum(a.values()) / 32
            y = 0.25 + 0.75 * sum(b.values()) / 140
            for w in self.bags[-1]:
                self.post[w].append(
                    (i, 1.5 * a[w] / (a[w] + 1.2 * x) + b[w] / (b[w] + 1.2 * y))
                )
        self.idf = {
            w: math.log((self.size + 1) / (len(entries) + 0.5))
            for w, entries in self.post.items()
        }

    def lexical(self, topic):
        scores = np.zeros(self.size)
        for w in sorted(topic):
            for i, tf in self.post.get(w, ()):
                scores[i] += tf * self.idf[w]
        return scores

    def search(self, question, sim, n):
        asked = terms(question).keys() - GENERIC
        dense = voting(sim)
        plain = dense + voting(self.lexical(asked))
        before = ranked(plain)
        support = Counter(w for i in before[:8] for w in self.bags[i])
        extra = [
            w
            for w, c in support.items()
            if c >= 3
            and w not in asked | GENERIC
            and len(w) >= 3
            and w.isalpha()
            and len(self.post[w]) <= self.size / 5
        ]
        extra.sort(key=lambda w: (-support[w] * self.idf[w], w))
        expansion = set(extra[:8])
        after = ranked(plain + 0.45 * voting(self.lexical(expansion)))
        return before[:n], after[:n], asked | expansion, len(expansion)

    def previous(self, order, topic):
        # Within the candidate graph keep the most recent earlier mention per
        # topic term. Multiple terms can point to the same earlier claim.
        last = {}
        links = []
        for i in sorted(order):
            hits = self.bags[i] & topic
            parents = defaultdict(float)
            for w in sorted(hits):
                if w in last:
                    parents[last[w]] += self.idf[w]
                last[w] = i
            links.extend(
                (i, j) for j in sorted(parents, key=lambda j: (-parents[j], -j))[:2]
            )
        return links


def inspect(execute, docs, keys, a, q, v, order, edges):
    paths = [[keys[i], keys[j]] for i, j in edges]
    rows = []
    for i in order:
        k = keys[i]
        turn, _, user, reply = docs[k]
        rows.append(
            {
                "ID": k,
                "Text": (user[:2200] + " " + reply[:240]).strip() or "empty",
                "Turn": turn,
                "Vector": a[i].tolist(),
            }
        )
    if not rows:
        return [], [], []
    data = execute(
        {
            "Query": q,
            "Vector": v.tolist(),
            "Reports": rows,
            "Links": paths,
            "Cut": max(x["Turn"] for x in rows),
            "Inspect": True,
        }
    )
    assert (data.get("Live") or []) == paths
    flat = data["Flat"] or []
    joint = data["Joint"] or []
    assert set(flat) <= {keys[i] for i in order}
    return flat, joint, paths


def run(s, notes, prior, dialogue, out):
    verify(notes, dialogue, "rank-seal.csv", "dialogue-links")
    (out / "probe").symlink_to(prior / "base/graph/probe")
    (out / "rank").mkdir()
    seals = []
    with graph(out) as execute:
        for scope, docs, queries, sims in inputs(s, notes):
            path = out / "rank" / (scope + ".json")
            records = load(dialogue / "rank" / path.name)
            with np.load(matrix(s, scope)) as f:
                a = f["a"]
            keys = list(docs)
            index = Index([(u, r) for _, _, u, r in docs.values()])
            result = []
            for j, (old, prompt, sim) in enumerate(
                zip(records, queries, sims, strict=True)
            ):
                question = prompt["question"]
                n = old["live"]
                base, expanded, topic, count = index.search(question, sim, n)
                links = index.previous(expanded, topic)
                flat, joint, paths = inspect(
                    execute, docs, keys, a, question, a[len(keys) + j], expanded, links
                )
                pooled = [keys[i] for i in expanded]
                result.append(
                    {
                        "base": [keys[i] for i in base],
                        "expanded": pooled,
                        "extra": count,
                        "paths": paths,
                        "flat": flat,
                        "joint": joint,
                    }
                )
            path.write_text(json.dumps(result, separators=(",", ":")))
            seals.append({"file": "rank/" + path.name, "sha256": sha(path)})
            print(scope, flush=True)
    assert len(seals) == 100
    save(out / "rank-seal.csv", seals)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
