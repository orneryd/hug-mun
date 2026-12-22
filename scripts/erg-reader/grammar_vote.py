"""A soft, question-to-evidence vote. Neither a parser nor its alternatives certify facts."""

import json
import sys
from collections import Counter
from pathlib import Path
from typing import NamedTuple

import numpy as np
import read_pairs
import report_pairs
from measure import save
from project_rows import project

ARMS = (
    "neutral_pair",
    "dependency",
    "grammar",
    "agreement",
    "expanded",
    "expanded_agreement",
)
SKIP = {
    "i",
    "you",
    "your",
    "he",
    "him",
    "she",
    "her",
    "it",
    "its",
    "we",
    "us",
    "they",
    "them",
    "who",
    "whom",
    "which",
    "what",
    "me",
    "my",
    "mine",
    "our",
    "their",
    "this",
    "that",
    "these",
    "those",
    "someone",
    "something",
    "myself",
    "herself",
    "himself",
    "itself",
    "ourselves",
    "yourself",
    "yourselves",
    "themselves",
}


class Event(NamedTuple):
    start: int
    lemma: str
    actor: str
    patient: str


def project_reading(text, idx, frames):
    for j, frame in enumerate(frames):
        end = frame[3]
        lo = max(0, end - 240)
        row = project(text, (idx, lo, min(len(text), lo + 240), j), frames, None, [])
        assert row["kind"] == "provisional" and row["value"] is None

        yield row


def as_event(text, row):
    start = row["predicate"]["start"]

    def label(span):
        if not span:
            return ""
        token = text[span["start"] : span["stop"]].strip(" .,:;!?()[]*\"'“”").casefold()
        return token if token.isalpha() and token not in SKIP else ""

    return Event(
        start, row["lemma"].casefold(), label(row["subject"]), label(row["object"])
    )


def events(text, idx, frames):
    return (as_event(text, row) for row in project_reading(text, idx, frames))


def agreed(readings):
    # Intersect each non-empty role on a common predicate at the same offset.
    if not readings:
        return set()
    result = set()
    for e in readings[0]:
        group = [[x for x in reading if x[:2] == e[:2]] for reading in readings]
        if all(len(g) == 1 for g in group):
            result.add(
                Event(
                    e.start,
                    e.lemma,
                    e.actor if all(g[0].actor == e.actor for g in group) else "",
                    e.patient if all(g[0].patient == e.patient for g in group) else "",
                )
            )
    return result


def score(q, d):
    if not q.lemma or q.lemma != d.lemma:
        return 0
    return (
        2
        + 3 * int(bool(q.actor) and q.actor == d.actor)
        + 3 * int(bool(q.patient) and q.patient == d.patient)
    )


def vote(qs, ds):
    return max((score(a, b) for a in qs for b in ds), default=0)


def load(src, out):
    units = json.loads((src / "units.json").read_text())
    mapping = json.loads((src / "map.json").read_text())
    subsets = {
        "questions": [i for rows in mapping["queries"].values() for i, _ in rows],
        "replies": [
            j
            for rows in mapping["queries"].values()
            for _, d in rows
            for j in d.values()
        ],
        "reports": [i for row in mapping["reports"].values() for i in row],
    }
    allarms = {}
    stats = []
    examples = []
    for arm, name in (
        ("dependency", "spacy"),
        ("grammar", "mrs-frames"),
        ("expanded", "expanded-frames"),
    ):
        raw = json.loads((src / (name + ".json")).read_text())
        assert len(raw) == len(units)
        # Store interpretations per template. The caller's map keeps distinct
        # local addresses even when different reports use identical text.
        path = out / (arm + "-projection.json")
        path.write_text(
            json.dumps(
                [
                    [list(project_reading(units[i], i, r)) for r in group]
                    for i, group in enumerate(raw)
                ]
            )
        )
        graph = json.loads(path.read_text())
        frames = [
            [{as_event(units[i], row) for row in r} for r in group]
            for i, group in enumerate(graph)
        ]
        assert all(
            row["source"] == i and row["value"] is None
            for i, group in enumerate(graph)
            for r in group
            for row in r
        )
        allarms[arm] = [set().union(*g) for g in frames]
        strict = list(map(agreed, frames))
        if arm != "dependency":
            allarms["agreement" if arm == "grammar" else "expanded_agreement"] = strict
        for label, ids in subsets.items():
            stats.append(
                {
                    "arm": arm,
                    "kind": label,
                    "n": len(ids),
                    "unique": len(set(ids)),
                    "analysis": sum(bool(raw[i]) for i in ids),
                    "two": sum(len(raw[i]) > 1 for i in ids),
                    "event": sum(bool(allarms[arm][i]) for i in ids),
                    "both_roles": sum(
                        any(e.actor and e.patient for e in allarms[arm][i]) for i in ids
                    ),
                    "agreed_event": sum(bool(strict[i]) for i in ids),
                }
            )
        for j in mapping["probes"]:
            examples.append(
                {
                    "arm": arm,
                    "unit": j,
                    "readings": len(raw[j]),
                    "events": len(allarms[arm][j]),
                    "both": sum(bool(e.actor and e.patient) for e in allarms[arm][j]),
                    "negative": int(
                        any("negative_cue" in f[-1] for group in raw[j] for f in group)
                    ),
                    "modal": int(
                        any("modal_cue" in f[-1] for group in raw[j] for f in group)
                    ),
                    "question": int(
                        any("question" in f[-1] for group in raw[j] for f in group)
                    ),
                }
            )
    save(out / "parser.csv", stats)
    save(out / "examples.csv", examples)
    probes = []
    for arm, bank in allarms.items():
        probe = [bank[j] for j in mapping["probes"]]
        for a, b in (
            (3, 0),
            (3, 1),
            (3, 2),
            (3, 4),
            (3, 5),
            (3, 6),
            (10, 7),
            (10, 8),
            (10, 9),
            (10, 11),
        ):
            probes.append(
                {
                    "arm": arm,
                    "question": a,
                    "report": b,
                    "vote": vote(probe[a], probe[b]),
                }
            )
    save(out / "probe_votes.csv", probes)
    return mapping, allarms


def run(src, s, t, w, x, z, prior, baseline, out):
    mapping, banks = load(src, out)
    totals = Counter()

    def rank(arm, key, eligible, base):
        if arm == "neutral_pair":
            return arm, base
        rows = banks[arm]
        if len(key) == 2:
            scope, i = key
            a, pool = mapping["queries"][scope][i]
            assert pool.keys() <= eligible
            query = rows[a]
            docs = {k: rows[j] for k, j in pool.items()}
            corpus = "beam"
        else:

            def bundle(k):
                return set().union(*(rows[j] for j in mapping["reports"][k]))

            query = bundle(key[-1])
            docs = {k: bundle(k) for k in eligible}
            corpus = "reports"
        points = {k: vote(query, d) for k, d in docs.items()}
        record = totals[arm, corpus]
        record.update(
            views=1,
            no_pool=int(not points),
            comparisons=len(points),
            can_compare=sum(bool(query and d) for d in docs.values()),
            any_vote=int(any(points.values())),
            verb_only=sum(n == 2 for n in points.values()),
            one_role=sum(n == 5 for n in points.values()),
            both_roles=sum(n == 8 for n in points.values()),
        )
        return "neutral_pair", {
            **base,
            **{k: base[k] + n * 10**9 for k, n in points.items()},
        }

    for a in ARMS[1:]:
        for group in ("beam", "reports"):
            totals[a, group] = Counter()
    read_pairs.run(s, x, z, prior, out, arms=ARMS, rerank=rank)

    # "expanded" already names a historical police control.
    def report_rank(arm, key, eligible, base):
        return rank(arm.removeprefix("test_"), key, eligible, base)

    report_pairs.run(
        s,
        t,
        w,
        x,
        z,
        prior,
        out,
        arms=tuple("test_" + a for a in ARMS),
        rerank=report_rank,
    )
    save(
        out / "votes.csv", [dict(arm=a, corpus=c, **r) for (a, c), r in totals.items()]
    )
    differences = {a: Counter() for a in ARMS}
    for scope in mapping["queries"]:
        path = "depth/" + scope + ".npz"
        with np.load(out / path) as d, np.load(baseline / path) as b:
            for k in (
                "ids",
                "neutral_pair",
                "neutral_pairrank",
                "neutral_pairheld",
                "neutral_paircost",
            ):
                assert np.array_equal(d[k], b[k])
            ctl = d["neutral_pairrank"]
            for a in ARMS:
                ranks = d[a + "rank"]
                assert np.array_equal(ranks > 0, ctl > 0)
                assert np.array_equal(ranks[(ctl > 4)], ctl[(ctl > 4)])
                dif = (d[a] != d["neutral_pair"]).any(axis=1)
                differences[a].update(
                    n=len(dif),
                    reranked=int((ranks != ctl).any(axis=1).sum()),
                    first=int(((ranks == 1) != (ctl == 1)).any(axis=1).sum()),
                    different=int(dif.sum()),
                )
    save(out / "differences.csv", [dict(arm=a, **r) for a, r in differences.items()])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
