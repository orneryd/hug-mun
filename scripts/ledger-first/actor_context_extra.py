"""Exploratory reranking of the identical visible evidence. No evaluator inputs."""

import itertools
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

from actor_context import STUDY, supports
from clauses import csv_rows
from identity_slots_dates import verify
from independent_search import STOP, normalize
from measure import save, sha
from reader import load
from role_match import local_frames, order
from role_match_boost import candidates
from role_match_graph import read_cache
from role_match_inputs import STUDY as PREV
from role_match_inputs import bundles
from role_match_reports import reports
from timeline_axes import index, keywords

ARMS = ("prior", "explicit", "perspective", "discount", "phrase", "combined")


def pairs(text):
    words = [
        normalize(w)
        for w in re.findall(r"[a-z0-9]+", text.casefold())
        if w not in STOP and len(w) > 2
    ]
    return set(itertools.pairwise(words))


def rerank(mat, queries, parsed, frames, ranks, rewritten, same):
    bank = {int(k[1:]): v for k, v in mat.items()}
    idx = index(bank, {w for q in queries for w in keywords(q)})
    _, lengths, idf = idx
    count = Counter(w for q in queries[1:] for w in keywords(q))
    result = {m: [] for m in ARMS}
    rows = []
    for i, text in enumerate(queries):
        query = parsed[text][1]
        new = rewritten[text] if i else query
        for a, b in zip(query, new, strict=True):
            assert a == b or (not a[0] and b == ["@speaker", *a[1:]])
        scores = {m: {} for m in ARMS}
        term_pairs = pairs(text)
        terms = keywords(text)
        add = 0
        for addr, (base, prior) in candidates(text, *idx, ranks).items():
            t, j = addr
            raw = bank[t][j][2]
            bonus = int(bool(term_pairs & pairs(raw)))
            ordinary = supports(query, frames[addr], same, "", "")
            shifted = supports(new, frames[addr], same, "", "")
            add += int(shifted and not ordinary)
            discount = base
            if i:
                discount = sum(
                    idf[w] / math.sqrt(count[w]) for w in sorted(terms & keywords(raw))
                ) / math.sqrt(8 + lengths[addr])
            scores["prior"][addr] = base + prior
            scores["explicit"][addr] = base + prior + 0.5 * ordinary
            scores["perspective"][addr] = base + prior + 0.5 * shifted
            scores["discount"][addr] = discount + prior
            scores["phrase"][addr] = base + prior + bonus
            scores["combined"][addr] = discount + prior + bonus
        for m in ARMS:
            result[m].append(order(scores[m])[:3])
        if i:
            rows.append(
                {
                    "line": i,
                    "shifted": int(new != query),
                    "added": add,
                    "first": int(
                        result["perspective"][-1][:1] != result["explicit"][-1][:1]
                    ),
                }
            )
    return result, rows


def protect(original, suggested):
    if suggested and suggested[0] in original:
        return [suggested[0], *[x for x in original if x != suggested[0]]]
    return original


def extend(results):
    results["protected"] = [
        protect(a, b)
        for a, b in zip(results["prior"], results["combined"], strict=True)
    ]
    for old, new in zip(results["prior"], results["protected"], strict=True):
        assert sorted(old) == sorted(new)


def run(s, notes, base, axes, packets, windows, role, original, out):
    verify(notes, original, "seal.csv", STUDY)
    verify(notes, role, "seal.csv", PREV)
    parsed = read_cache(role)
    previous = load(original / "choices.json")
    new = load(out / "perspective.json")
    choices, signals = {}, []
    for scope, views in bundles(s, notes, base, axes, packets):
        blind = load(s / "beam-m3-2026-12-17/data" / scope / "blind.json")
        for key, (q, draft, mat) in views.items():
            item = blind[int(key.rsplit("_", 1)[0].rsplit("-", 1)[1]) - 1]
            assert item["question"] == q
            ranks = {int(k[1:]): i for i, k in enumerate(item["ranks"], 1)}
            result, rows = rerank(
                mat, [q, *draft], parsed, local_frames(mat, parsed), ranks, new, True
            )
            assert all(result[m] == previous[key][m] for m in ("prior", "explicit"))
            result["hybrid"] = previous[key]["hybrid"]
            choices[key] = result
            signals.extend(dict(key=key, **r) for r in rows)
        print(scope, flush=True)
    assert len(choices) == 4000
    save(out / "shifts.csv", signals)
    (out / "choices.json").write_text(json.dumps(choices, separators=(",", ":")))

    def independent(mat, queries, parsed, frames, speakers):
        assert not any(speakers.values())
        return rerank(mat, queries, parsed, frames, {}, new, False)

    reports(notes, base, windows, out, parsed, [], independent, ARMS)

    def limited(*args):
        result, rows = independent(*args)
        extend(result)
        return result, rows

    protected = out / "protected"
    protected.mkdir()
    for result in choices.values():
        extend(result)
    (protected / "choices.json").write_text(json.dumps(choices, separators=(",", ":")))
    reports(notes, base, windows, protected, parsed, [], limited, (*ARMS, "protected"))
    save(
        protected / "protected-seal.csv",
        [
            {"file": f, "sha256": sha(protected / f)}
            for f in ("choices.json", "reports-run.csv")
        ],
    )
    for a, b in zip(
        csv_rows(original / "reports-run.csv"),
        csv_rows(out / "reports-run.csv"),
        strict=True,
    ):
        assert all(
            a[k] == b[k]
            for k in (
                "stage",
                "cut",
                "report",
                "vehicle",
                "history",
                "prior",
                "explicit",
            )
        )
    save(
        out / "exploratory-seal.csv",
        [
            {"file": f, "sha256": sha(out / f)}
            for f in (
                "choices.json",
                "perspective.json",
                "shifts.csv",
                "reports-run.csv",
                "history.csv",
                "pair-checks.json",
            )
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
