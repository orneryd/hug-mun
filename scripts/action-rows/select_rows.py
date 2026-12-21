"""Blind extraction of compact, source-addressable evidence from native NornicDB exports."""

import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from encode import check, projections, signature
from independent_search import terms
from measure import save, sha
from reply_score import tables
from span_read import inputs
from window_pack import matrix

CAP = 240


def window(text, left, right):
    start = max(0, min((left + right - CAP) // 2, len(text) - CAP))
    return start, min(len(text), start + CAP)


def bounds(text, f, context):
    lo, hi, v, w = f[:4]
    if hi - lo > CAP:
        return window(text, v, w)
    if context:
        return window(text, lo, hi)
    return lo, hi


def candidates(text, frames, wanted):
    def keys(s):
        return frozenset(terms(s)) & wanted

    last = max(0, len(text) - CAP)
    starts = [*range(0, last, 80), last]
    windows = [(i, keys(text[i : i + CAP])) for i in starts]
    spans = []
    for row in frames:
        lo, hi = bounds(text, row, False)
        _, _, v, w, lemma, actor, obj, _ = row
        assert lo <= v < w <= hi and text[v:w]
        focused = keys(lemma + " " + text[v:w])
        for role in (actor, obj):
            if role:
                a, b = role
                assert 0 <= a < b <= len(text)
                focused = focused | keys(text[a:b])
        spans.append((keys(text[lo:hi]), focused))
    return windows, spans


def vote(order, n):
    out = np.zeros(n)
    out[order] = 1 / (61 + np.arange(len(order)))
    return out


def ties(match):
    result = np.zeros(len(match))
    above = 0
    for value in sorted(set(match), reverse=True):
        if value == 0:
            break
        group = match == value
        n = int(group.sum())
        result[group] = 1 / (61 + above + (n - 1) / 2)
        above += n
    return result


def pick(keys, reports, frames, bank, query, scores, guided, original):
    index = {x: i for i, x in enumerate(keys)}
    plus = scores + 0.5 * vote([index[x] for x in guided], len(keys))
    first = np.argsort(-plus, kind="stable")
    best = {}
    match = np.zeros(len(keys))
    for i, k in enumerate(keys):
        for j, (content, core) in enumerate(bank[k][1]):
            hit = len(content & query) + len(core & query)
            if j == 0 or hit > match[i]:
                match[i] = hit
                best[k] = j
    order = np.argsort(-match, kind="stable")
    focus = 0.5 * vote(order[match[order] > 0], len(keys))
    action = plus + focus
    any_span = np.array(
        [max(len(content & query) for _, content in bank[k][0]) for k in keys]
    )
    span_order = np.argsort(-any_span, kind="stable")
    lexical = 0.5 * vote(span_order[any_span[span_order] > 0], len(keys))
    anchor = scores + 0.5 * vote([index[x] for x in original], len(keys))
    reranked = np.argsort(-action, kind="stable")
    flat = np.argsort(-scores, kind="stable")

    def row(i, mode):
        k = keys[i]
        text = reports[k]
        j = best.get(k)
        if mode == "prefix":
            return [k, 0, min(CAP, len(text)), None]
        if mode in {"lexical", "window_vote"} or j is None:
            lo = max(bank[k][0], key=lambda x: len(x[1] & query))[0]
            return [k, lo, min(lo + CAP, len(text)), None]
        lo, hi = bounds(text, frames[k][j], mode != "clause")
        return [k, lo, hi, j]

    return {
        mode: [row(i, mode) for i in seq[:48]]
        for mode, seq in [
            ("flat", flat),
            ("prefix", first),
            ("lexical", first),
            ("clause", first),
            ("context", first),
            ("action", reranked),
            ("window_vote", np.argsort(-(plus + lexical), kind="stable")),
            ("tied", np.argsort(-(plus + 0.5 * ties(match)), kind="stable")),
            ("unguided", np.argsort(-(scores + focus), kind="stable")),
            ("base_vote", np.argsort(-(anchor + focus), kind="stable")),
            ("mix", np.argsort(-(plus + 0.5 * (focus + lexical)), kind="stable")),
        ]
    }


def run(s, notes, prior, out):
    guided = tables(prior, "native.jsonl")
    stats = Counter()
    inventory = []

    def native():
        with (out / "actions.jsonl").open() as f:
            for line in f:
                value = json.loads(line)
                path = out / "spans" / (value["scope"] + ".json")
                assert not path.exists()
                path.write_text(json.dumps(value, separators=(",", ":")))

    (out / "spans").mkdir()
    native()
    with (out / "selected.jsonl").open("x") as dest:
        for k, docs, blind, sims in inputs(s, notes):
            native_path = out / "spans" / (k + ".json")
            g = json.loads(native_path.read_text())
            assert g["scope"] == k and g["answers"] == guided.pop(k)
            spans = g["spans"]
            original = json.loads((out / "input" / (k + ".json")).read_text())
            texts = {r["id"]: r["text"] for r in original["reports"]}
            keys = list(docs)
            assert keys == list(texts) and spans.keys() == texts.keys()
            assert all(texts[x] == docs[x][2] for x in keys)
            strings = projections([q["question"] for q in blind])
            with (
                np.load(prior.parent / "vectors" / (k + ".npz")) as blob,
                np.load(matrix(s, k)) as db,
            ):
                assert blob["digest"].item() == signature(strings)
                a = blob["a"]
                check(a.reshape(-1, 1024), 60)
                focus = a[:, 2, :] @ db["a"][:-20].T
            queries = [frozenset(terms(t[2])) for t in strings]
            wanted = frozenset().union(*queries)
            bank = {x: candidates(texts[x], spans[x], wanted) for x in keys}
            for actions in spans.values():
                stats.update(
                    reports=1,
                    empty=int(not actions),
                    multiple=int(len(actions) > 1),
                    actions=len(actions),
                )
                for f in actions:
                    stats.update(
                        actor=int(bool(f[5])),
                        obj=int(bool(f[6])),
                        both=int(bool(f[5] and f[6])),
                        cued=int(bool(f[7])),
                    )
                    stats.update(f[7])
            rows = []
            for i, (query, hit) in enumerate(zip(queries, g["answers"], strict=True)):
                first = np.argsort(-sims[i], kind="stable")
                topic = (
                    first
                    if strings[i][2] == strings[i][0]
                    else np.argsort(-focus[i], kind="stable")
                )
                scores = vote(first, len(keys)) + vote(topic, len(keys))
                rows.append(
                    pick(
                        keys,
                        texts,
                        spans,
                        bank,
                        query,
                        scores,
                        hit["guided"],
                        hit["base"],
                    )
                )
            print(
                json.dumps({"scope": k, "answers": rows}, separators=(",", ":")),
                file=dest,
                flush=True,
            )
            inventory.append(
                {
                    "scope": k,
                    "parsed": sha(out / "parsed" / (k + ".json")),
                    "graph": sha(native_path),
                }
            )
    assert not guided
    save(out / "inventory.csv", inventory)
    save(out / "ingestion.csv", [stats])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
