"""Search every eligible reply by event before merging with the lexical ranks."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import read_pairs
import report_pairs
from conservative import prefer
from examples import NOTES
from index_events import Index, materialize
from measure import save
from merge_priority import arrange, event_order
from reports import table

REFERENCES = ("any_ref", "same_ref", "named_ref")
RAW = ("whole", "passage", "exchange_raw", "whole_list")
ARMS = (
    "neutral_pair",
    "late",
    "fused",
    "reserve",
    "closed",
    "no_guide",
    "parent",
    "lex_four",
    "fused_four",
    *RAW,
    *REFERENCES,
)


def union_best(direct, via):
    result = direct.copy()
    for k, w in via.items():
        if k not in result or w[0] > result[k][0]:
            result[k] = w
    return result


class Planner:
    def __init__(self, prior, x, src):
        self.x = x
        self.src = src
        self.questions = json.loads((prior / "questions.json").read_text())
        reports = self.questions["fiction"]
        raw = table(NOTES / "reports.csv")
        assert {k: t for k, (t, _) in reports.items()} == {
            k: v["text"] for k, v in raw.items()
        }
        self.reports = Index(
            {k: {"content": t} for k, (t, _) in reports.items()},
            {k: f for k, (_, f) in reports.items()},
        )
        self.audit = {}
        self.promotions = defaultdict(Counter)
        self.summary = defaultdict(Counter)
        self.totals = Counter()
        self.last = None
        self.flags = json.loads((src / "gate/status.json").read_text())

    def open_scope(self, scope, docs, parents, spans):
        name = scope + ".json"
        self.replies = self.users = None
        actual = json.loads((self.src / "input" / name).read_text())["reports"]
        frozen = json.loads((self.src / "frames" / name).read_text())
        assert len(actual) == len(frozen)
        assert {r["id"]: r["text"] for r in actual} == {
            k: v["content"] for k, v in docs.items() if v["role"] == "assistant"
        }
        assert frozen.keys() == {r["id"] for r in actual}
        self.replies = Index(docs, frozen)
        self.users = Index(docs, spans)
        self.parents = parents
        queries = json.loads((self.x / "queries" / name).read_text())["reads"]
        assert [t for t, _ in self.questions[scope]] == [row["text"] for row in queries]
        self.audit[scope] = []
        self.totals.update(
            histories=1,
            replies=len(actual),
            actions=self.replies.size,
            oversize=self.replies.unsupported,
            user_actions=self.users.size,
        )

    def lookup(self, key, eligible, base, boost):
        beam = len(key) == 2
        scope, i = key if beam else ("fiction", key[-1])
        text, frames = self.questions[scope][i]
        query = [materialize("query", text, f) for f in frames]
        reasons = {}
        index = self.replies if beam else self.reports
        self.signals = {name: set() for name in REFERENCES}
        self.limit = max((len(q.refs) for q in query), default=0)
        self.direct = index.search(
            query, {k: k for k in eligible}, reasons, self.signals
        )
        via = (
            self.users.search(query, {self.parents[k]: k for k in eligible})
            if beam
            else {}
        )
        self.extended = union_best(self.direct, via)
        self.ranked = event_order(self.direct, base, boost)
        self.last = key
        if beam:
            assert len(self.audit[scope]) == i
            self.audit[scope].append(
                {
                    "parsed": bool(query),
                    "events": self.ranked,
                    "via": sorted(via),
                    "reasons": {
                        k: reasons[k]
                        for k in sorted(reasons.keys() - self.direct.keys())
                    },
                }
            )

    def __call__(self, arm, key, eligible, base, boost, sides, links=None):
        if self.last != key:
            self.lookup(key, eligible, base, boost)
        name = arm.removeprefix("test_")
        assert name in ARMS
        evidence = self.extended if name == "parent" else self.direct
        ranked = self.ranked
        if name == "closed":
            ranked = [k for k in ranked if evidence[k][0][0] == 2]
        elif name == "no_guide":
            ranked = event_order(evidence, base, {})
        elif name == "parent":
            ranked = event_order(evidence, base, boost)

        def order(lexical, score):
            if name in RAW:
                flags = {}
                for k in lexical[:4]:
                    if links is None:
                        flags[k] = self.flags[f"{key[0]}/{key[1]}/{k}"]
                    else:
                        mate = links[k][2]
                        first, complete = self.flags[f"fiction/0/{k}"]
                        flags[k] = (
                            first,
                            complete and self.flags[f"fiction/0/{mate}"][1],
                        )
                queue = prefer(lexical, sides, flags, name)
                assert set(queue) == set(lexical)
                if name != "whole_list":
                    assert queue[4:] == lexical[4:]
                return queue
            promote = []
            if name in REFERENCES:
                promote = [k for k in ranked if k in self.signals[name]][: self.limit]
                self.promotions["beam" if len(key) == 2 else "fiction", name].update(
                    n=1,
                    open_query=int(bool(self.limit)),
                    two_slots=int(self.limit == 2),
                    trigger=int(bool(promote)),
                    two_promoted=int(len(promote) == 2),
                    outside=int(bool(set(promote) - set(lexical))),
                )
            queue = arrange(lexical, ranked, name, score, promote=promote)
            front = set(queue[:4])
            old = set(lexical)
            assert front <= old.union(ranked)
            if name == "late":
                assert front == set(lexical[:4])
            if name.endswith("_four"):
                assert len(queue) <= 4
            else:
                assert old <= set(queue)
            corpus = "beam" if len(key) == 2 else "fiction"
            self.summary[corpus, name].update(
                requests=1,
                eligible=len(eligible),
                signals=len(ranked),
                any_signal=int(bool(ranked)),
                outside=len(set(ranked) - old),
                promoted=len(front - set(lexical[:4])),
                bypassed=len(front - old),
                overlap=len(front.intersection(ranked)),
                negative=sum(
                    "negative_cue" in evidence[k][-1]
                    for k in front.intersection(ranked)
                ),
                modal=sum(
                    "modal_cue" in evidence[k][-1] for k in front.intersection(ranked)
                ),
            )
            return queue

        return order


def control(arm, key, eligible, base):
    return "neutral_pair", base


def check(out, previous, scopes):
    totals = {a: Counter() for a in ARMS}
    refs = {a: Counter() for a in REFERENCES}
    for scope in scopes:
        file = "depth/" + scope + ".npz"
        with np.load(out / file) as d, np.load(previous / file) as b:
            for k in (
                "ids",
                "neutral_pair",
                "neutral_pairheld",
                "neutral_paircost",
                "neutral_pairrank",
            ):
                assert np.array_equal(d[k], b[k]), (scope, k)
            ctl = d["neutral_pairrank"]
            original = d["neutral_pair"]
            for a in REFERENCES:
                refs[a].update(
                    changed_ranks=int(
                        (d[a + "rank"] != d["fusedrank"]).any(axis=1).sum()
                    ),
                    changed_delivery=int((d[a] != d["fused"]).any(axis=1).sum()),
                )
            for a in ARMS:
                rank = d[a + "rank"]
                if a.endswith("_four"):
                    full = d[
                        ("fused" if a == "fused_four" else "neutral_pair") + "rank"
                    ]
                    assert np.array_equal(rank, np.where(full <= 4, full, 0))
                dif = (d[a] != original).any(axis=1)
                totals[a].update(
                    n=len(dif),
                    reranked=int((rank != ctl).any(axis=1).sum()),
                    first=int(((rank == 1) != (ctl == 1)).any(axis=1).sum()),
                    different=int(dif.sum()),
                )
    save(out / "reference_changes.csv", [dict(arm=k, **v) for k, v in refs.items()])
    save(out / "differences.csv", [dict(arm=a, **v) for a, v in totals.items()])


def run(s, t, w, x, z, prior, previous, src, out):
    planner = Planner(prior, x, src)
    read_pairs.run(s, x, z, prior, out, arms=ARMS, rerank=control, planner=planner)
    assert planner.totals["replies"] == 163557
    save(
        out / "index.csv", [dict(planner.totals, fiction_actions=planner.reports.size)]
    )
    (out / "audit.json").write_text(json.dumps(planner.audit, sort_keys=True))
    check(out, previous, planner.audit)
    report_pairs.run(
        s,
        t,
        w,
        x,
        z,
        prior,
        out,
        arms=tuple("test_" + a for a in ARMS),
        rerank=control,
        planner=planner,
    )
    save(
        out / "pronouns.csv",
        [dict(corpus=c, arm=k, **v) for (c, k), v in planner.promotions.items()],
    )
    save(
        out / "frontier.csv",
        [dict(corpus=c, arm=a, **v) for (c, a), v in planner.summary.items()],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
