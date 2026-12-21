"""Reorder an existing walk using candidate terms. No new evidence from a hint."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from bound_search import rank
from field_view import FieldReader
from measure import save
from parent_rank import rr
from search_chain import permute

from align import proposals, rotation, tokens
from prepare_bridges import source
from stage import trim

ARMS = ("walk", "paired", "rotated")


def load(graph, k, reader):
    file = k + ".json"
    data = json.loads((graph / "projected" / file).read_text())
    trained = json.loads((graph / "pairs" / file).read_text())
    by = defaultdict(list)
    for term, word, weight, ids in data["rows"]:
        by[term].append([word, weight, [[i, i] for i in ids]])
    groups = [reader.episode[x] for x in reader.keys]
    for mapping in trained.values():
        for choices in mapping.values():
            for item in choices:
                item[2] = trim(item[2], groups)
    assert trained["paired"] == by
    return {"paired": by, "rotated": trained["rotated"]}, data["answers"]


def rerank(walk, terms, docs, postings, groups, links):
    votes = np.zeros(len(walk))
    hints = {}
    for term in sorted(terms):
        for key, _, _ in links.get(term, []):
            for i in postings[key]:
                if i in hints:
                    continue
                matches = list(proposals(links, groups, i, terms, docs[i]))
                if matches:
                    hint = max(matches, key=lambda m: m[2])
                    votes[i] = min(0.5, hint[2])
                    hints[i] = hint
    scores = rr(walk) * (1 + votes)
    return permute(walk[:24], walk[np.argsort(-scores[walk], kind="stable")]), hints


def hint_row(reader, i, hint):
    term, word, weight, examples = hint
    return {
        "candidate": reader.keys[i],
        "term": term,
        "word": word,
        "weight": weight,
        "examples": [[reader.keys[a], reader.replies[b]] for a, b in examples],
        "challenges": reader.challenges[reader.keys[i]],
        "decision": None,
        "status": "search_only",
    }


def run(s, graph, out):
    dest = out / "orders"
    dest.mkdir()
    totals = defaultdict(Counter)
    with (s / "field-observations-v1/final/fields.jsonl").open() as f:
        for g in map(json.loads, f):
            k = g["scope"]
            file = k + ".json"
            reader = FieldReader(s / "chain-reader-v1/final/chains", g)
            groups = [reader.episode[x] for x in reader.keys]
            _, texts, replies = source(s, k)
            docs = list(map(tokens, texts))
            postings = defaultdict(list)
            for i, words in enumerate(docs):
                for word in words:
                    postings[word].append(i)
            links, answers = load(graph, k, reader)
            assert (
                answers
                == json.loads((s / "mention-units-v1/projected" / file).read_text())[
                    "answers"
                ]
            )
            # Check every retained supporting exchange before accepting the index.
            reply_tokens = list(map(tokens, replies))
            for arm, mapping in links.items():
                perm = list(range(len(docs))) if arm == "paired" else rotation(groups)
                for term, candidates in mapping.items():
                    for word, score, witnesses in candidates:
                        assert 0 < score <= 1 and len(witnesses) >= 2
                        for i, j in witnesses:
                            assert (
                                word in docs[i]
                                and term not in docs[i]
                                and term in reply_tokens[j]
                                and perm[i] == j
                            )
                totals[arm].update(links=sum(map(len, mapping.values())))
                reader.orders[arm] = np.empty_like(reader.orders["walk"])
            raw = json.loads((out / "input" / file).read_text())
            old = json.loads((s / "bound-reader-v1/replay/bound" / file).read_text())
            records = []
            for qi, (q, a) in enumerate(
                zip(raw["questions"], old["answers"], strict=True)
            ):
                walk = reader.orders["walk"][qi]
                fields = {"walk": a["ranking"]["bound"]}
                trace = {}
                for arm, mapping in links.items():
                    order, hints = rerank(
                        walk, tokens(q["text"]), docs, postings, groups, mapping
                    )
                    assert np.array_equal(
                        np.sort(order), np.arange(len(docs))
                    ) and np.array_equal(order[:24], walk[:24])
                    reader.orders[arm][qi] = order
                    shown = [
                        hint_row(reader, i, hints[i]) for i in order[:96] if i in hints
                    ]
                    trace[arm] = shown
                    totals[arm].update(
                        n=1,
                        vacant=int(not hints),
                        visible=len(shown),
                        any_visible=int(bool(shown)),
                        boosted=len(hints),
                        added=len(set(order[:96]) - set(walk[:96])),
                        changed=int(set(order[:96]) != set(walk[:96])),
                    )
                    view = reader.fetch(qi, count=96, arm=arm)
                    fields[arm] = rank(a["request"], view, g["values"], old["frames"])[
                        "ranking"
                    ]["bound"]
                records.append({"fields": fields, "hints": trace})
            (dest / file).write_text(json.dumps(records, separators=(",", ":")))
            np.savez(dest / (k + ".npz"), **{a: reader.orders[a] for a in ARMS})
            print(k, flush=True)
    assert all(row["n"] == 2000 for row in totals.values())
    save(out / "flow.csv", [dict(arm=k, **v) for k, v in totals.items()])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
