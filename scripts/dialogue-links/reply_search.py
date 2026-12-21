"""Find earlier exchanges from both sides. No reference data in retrieval."""

import json
import re
import sys
from pathlib import Path

from clauses import csv_rows
from discover import graph
from independent_search import lexical, terms, top
from measure import save, sha
from reader import load
from span_read import inputs
from witness import vector

BREAK = re.compile(r"(?:^|\n+|(?<=[.!?])\s+)\s*")
REQUEST = re.compile(
    r"\?|^\s*(?:please|show|give|help|explain|suggest|recommend|write|describe|list|tell|create|find|summarize|compare|what|how|when|which|where|why|who|could|can|would)\b",
    re.IGNORECASE,
)
DECLINE = re.compile(
    r"\b(?:I (?:cannot|can.t|don.t know|am unable)|could you clarify|need more information)\b",
    re.IGNORECASE,
)


def adjacent(turns, cut):
    # No text similarity can create a reply when the speaker or cutoff fails.
    return {
        (i, i + 1)
        for i in range(1, min(cut, len(turns)))
        if turns[i - 1]["role"] == "user"
        and turns[i]["role"] == "assistant"
        and turns[i - 1]["content"].strip()
        and turns[i]["content"].strip()
    }


def focus(text, q, back, width):
    # Choose an exact substring. End of message is a possible start minus the width.
    if len(text) <= width:
        return 0
    starts = {min(m.end(), len(text) - width) for m in BREAK.finditer(text)}
    starts.update(range(0, len(text) - width + 1, width // 2))
    starts.add(len(text) - width)

    def score(i):
        keys = terms(text[i : i + width]).keys()
        return (3 * len(keys & q) + len(keys & back), -i)

    return max(starts, key=score)


def label(user, reply):
    if not REQUEST.search(user):
        return "adjacent"
    if DECLINE.search(reply):
        return "uncertain"
    return "response" if terms(user).keys() & terms(reply).keys() else "adjacent"


def representation(key, turn, body):
    return {
        "ID": key,
        "Turn": turn,
        "Text": body,
        "Vector": vector(body if any(len(w) > 2 for w in terms(body)) else "message"),
    }


def route(docs, question, seeds, second, execute):
    candidates = list(dict.fromkeys(seeds[:24] + second[:24]))
    q = set(terms(question))
    reports = []
    links = []
    clips = {}
    for key in candidates:
        turn, _, user, answer = docs[key]
        if not answer or not user:
            continue
        aid = "a" + str(turn + 1)
        u = focus(user, q, set(), 120)
        b = set(terms(user[u : u + 120]))
        a = focus(answer, q, b, 160)
        chose = answer[a : a + 160]
        clips[key] = [u, a, label(user, answer)]
        links.append([aid, key])
        reports.extend(
            [
                representation(key, turn, user[u : u + 120]),
                representation(aid, turn + 1, chose),
            ]
        )
    if not links:
        return {
            "clips": {},
            "Flat": [],
            "Joint": [],
            "live": 0,
            "seed": seeds[:24],
            "second": second,
        }
    data = execute(
        {
            "Reports": reports,
            "Links": links,
            "Query": question,
            "Vector": vector(question),
            "Cut": max(r["Turn"] for r in reports),
            "Inspect": True,
        }
    )
    assert data["Live"] == links

    def order(method):
        ranked = data.get(method) or []
        out = list(
            dict.fromkeys(
                x if x.startswith("u") else "u" + str(int(x[1:]) - 1) for x in ranked
            )
        )
        assert set(out) <= clips.keys()
        return out

    return {
        "clips": clips,
        "Flat": order("Flat"),
        "Joint": order("Joint"),
        "live": len(links),
        "seed": seeds[:24],
        "second": second,
    }


def run(s, notes, prior, trace, out):
    assert sha(trace / "base/seal.csv") == sha(notes / "find-prior/seal.csv")
    hashes = {r["scope"]: r["sha256"] for r in csv_rows(trace / "base/seal.csv")}
    dest = out / "rank"
    dest.mkdir()
    (out / "probe").symlink_to(prior / "base/graph/probe")
    sealed = []
    with graph(out) as execute:
        for scope, docs, blind, _ in inputs(s, notes):
            file = scope + ".json"
            path = trace / "base/rank" / file
            assert sha(path) == hashes.pop(scope)
            prior_ranks = load(path)
            queries = [x["question"] for x in blind]
            lists = lexical((r[3] for r in docs.values()), [terms(q) for q in queries])
            results = []
            keys = list(docs)
            for q, row, weights in zip(queries, prior_ranks, lists, strict=True):
                assert row["Joint"]
                results.append(
                    route(docs, q, row["Joint"], top(keys, weights, True), execute)
                )
            (dest / file).write_text(json.dumps(results, separators=(",", ":")))
            sealed.append({"file": "rank/" + file, "sha256": sha(dest / file)})
            print(scope, flush=True)
    assert not hashes and len(sealed) == 100
    save(out / "rank-seal.csv", sealed)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
