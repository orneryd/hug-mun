"""Replay the frozen controls plus ingestion and protected expansion arms."""

import itertools
import json
import sys
from dataclasses import replace
from pathlib import Path

from chain_read import render
from clauses import LIMIT, NOTES, csv_rows, tokens
from intersection_loop import (
    adjacency,
    follow,
    fusion,
    loops,
    reconcile,
    report_trail,
    summarize,
)
from intersection_replay import replay
from measure import sha
from reader import load


def attach(state, owner):
    return tuple(
        tuple(replace(h, pos=owner.get(h.pos, h.pos)) for h in side) for side in state
    )


def extend(paths, first, candidates, cap):
    chosen = list(first)
    for k in candidates:
        if k not in chosen and len(render(paths, [*chosen, k])) <= cap:
            chosen.append(k)
            if len(chosen) == len(first) + 24:
                break
    return chosen


def adjacent(index):
    return adjacency(
        (a, b) for group in index.values() for a, b in itertools.pairwise(group)
    )


class Study:
    comparisons = (
        ("D", "A"),
        ("R", "D"),
        ("S", "R"),
        ("S", "D"),
        ("S", "A"),
        ("N", "A"),
        ("M", "A"),
        ("G", "A"),
        ("M", "N"),
        ("G", "N"),
        ("G", "M"),
    )

    def __init__(self, lab, out):
        self.lab = lab
        self.diagnostics = []
        self.seals = {r["scope"]: r["index_sha"] for r in csv_rows(out / "stores.csv")}
        self.saved = {
            (label, r["key"], int(r["index"]), r["arm"]): r
            for label in ("ceiling", "matched")
            for r in csv_rows(NOTES / "intersection" / (label + ".csv"))
            if r["arm"] in {"A", "D"}
        }

    def start(self, scope, corpus, edges):
        path = self.lab / "stores" / (scope + ".json")
        assert sha(path) == self.seals.pop(scope)
        obj = load(path)
        self.scope = scope
        self.corpus = corpus
        self.owner = obj["owner"]
        self.numeric = set(obj["numeric"])
        self.near = adjacent(corpus.index)
        self.temporal = edges[0]
        self.reports = obj["reports"]
        self.causal = adjacency(edges[1])
        self.related = adjacency([*self.temporal, *self.reports, *self.owner.items()])
        assert self.related.keys() <= corpus.paths.keys()

    def search(self, pool, apply, row, base, question, words, orders):
        seeds, trails = report_trail(row)
        graphs = [adjacency(self.temporal + trails + self.reports), self.causal]
        _, _, joint, stop = loops(
            pool, self.corpus, graphs, seeds, base, question, words
        )
        history = []
        for n, state in enumerate(joint, 1):
            mapped = attach(state, self.owner)
            raw, _ = reconcile(self.scope, state, n, apply)
            shared, verified = reconcile(self.scope, state, n, apply, self.owner)
            assert raw <= shared and not verified
            prev = seeds | ({h.pos for h in joint[n - 2][0]} if n > 1 else set())
            # Attribute a temporal hit only to links that could reach it this round.
            causal = {h.pos for h in mapped[1] if h.linked}

            def joint_hits(edges, causal=causal, prev=prev, state=state):
                reached = follow(adjacency(edges), prev)
                return len(
                    causal
                    & {
                        self.owner.get(h.pos, h.pos)
                        for h in state[0]
                        if h.linked and h.pos in reached
                    }
                )

            history.append(
                dict(
                    round=n,
                    **summarize(state),
                    raw=len(raw),
                    shared=len(shared),
                    shared_hops=summarize(mapped)["joint_hops"],
                    precedes=joint_hits(self.temporal),
                    report=joint_hits(self.reports + trails),
                    verified=len(verified),
                )
            )
        return (
            {
                "A": orders["A"],
                "D": orders["D"],
                "R": fusion(state, orders["A"], raw),
                "S": fusion(state, orders["A"], shared),
            },
            history,
            {"stop": stop, "rounds": n},
        )

    def expand(self, i, question, packets, tight, cap):
        original = packets["A"]
        have = set(original)
        near = follow(self.near, have) - have
        graph = follow(self.related, have) - have
        words = tokens(question)
        paths = self.corpus.paths
        for arm, prefer in (("N", set()), ("G", graph), ("M", near & self.numeric)):
            ranked = sorted(
                near | prefer,
                key=lambda k: (
                    k not in prefer,
                    -len(words & self.corpus.terms[k]),
                    paths[k]["Turn"],
                    paths[k]["Offset"],
                ),
            )
            packets[arm] = extend(paths, original, ranked, LIMIT)
            assert have <= set(packets[arm]) and len(render(paths, original)) == cap
            tight[arm] = list(original)

        added = {arm: sorted(set(packets[arm]) - have) for arm in ("G", "M", "N")}
        added["A"] = original

        self.diagnostics.append([self.scope, i, added])

    def check(self, label, scope, i, pair):
        for arm in ("A", "D"):
            assert {k: str(v) for k, v in pair[arm].items()} == self.saved.pop(
                (label, scope, i, arm)
            ), (label, scope, i, arm)
        for arm in ("N", "G", "M"):
            assert (
                pair[arm]["hit"] >= pair["A"]["hit"]
                and pair[arm]["visible"] >= pair["A"]["visible"]
            )


if __name__ == "__main__":
    lab, *args = map(Path, sys.argv[1:])
    study = Study(lab, args[-1])
    replay(*args, experiment=study)
    assert not study.saved and not study.seals
    (lab / "coverage-private.json").write_text(json.dumps(study.diagnostics))
