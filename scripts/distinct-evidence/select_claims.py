"""Propose reading order from provisional clauses. All source addresses survive."""

import json
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from bound_search import rank
from build_links import SKIP
from field_view import FieldReader
from measure import save
from requests_follow import forms, parts
from search_chain import permute

ARMS = ("walk", "mention", "literal", "shape", "detail")
CUE = re.compile(
    r"\b(?:not|never|no|won't|didn't|isn't|if|unless|perhaps|planned|maybe|might|actually|correction|instead|cancelled|canceled|will|must|could|before|after)\b|\d+(?:[.:/-]\d+)*|\?",
    re.IGNORECASE,
)


def keys(text, units, frames):
    # Whole clauses are still addressable by their upstream source and offsets.
    verbs = {x[2]: x for x in frames}
    literal = set()
    shape = set()
    topics = []
    for lo, hi, heads in units:
        clip = text[lo:hi]
        if not clip.strip():
            continue
        literal.add(clip.strip())
        words = frozenset(forms(clip) - SKIP)
        markers = tuple(CUE.findall(clip.casefold()))

        def arg(span, text=text):
            return text[slice(*span)].casefold() if span else ""

        predicates = tuple(
            (verbs[h][4], arg(verbs[h][5]), arg(verbs[h][6]), tuple(verbs[h][7]))
            for h in heads
        )
        key = (predicates, markers) if predicates else (words, markers)
        shape.add(key)
        topics.append((words, key))
    return literal, shape, topics, forms(text)


def delay(order, signatures):
    seen = set()
    keep = []
    repeats = []
    for pos, i in enumerate(order):
        sig = signatures[i]
        if pos >= 24 and sig and sig <= seen:
            repeats.append(i)
        else:
            keep.append(i)
        seen.update(sig)
    return keep + repeats, repeats


def details(order, bank, terms):
    seen = set()
    priority = []
    for pos, i in enumerate(order):
        candidates = {key for words, key in bank[i][2] if terms & words}
        fresh = bool(candidates - seen)
        if pos >= 24:
            priority.append((-(1.25 if fresh else 1) / (61 + pos), pos, i))
        seen.update(candidates)
    return list(order[:24]) + [r[-1] for r in sorted(priority)]


def warnings(terms, special, docs):
    visible = set().union(*docs)
    return {
        "empty_query": not terms,
        "missing": bool(terms - visible),
        "no_pair": len(terms) >= 2 and all(len(terms & d) < 2 for d in docs),
        "no_match": bool(terms) and not (terms & visible),
        "specific": bool(special - visible),
    }


def run(s, out):
    base = s / "entity-hops-v1"
    orders = out / "orders"
    orders.mkdir(parents=True)
    (out / "input").symlink_to(base / "combined/input", target_is_directory=True)
    syntax = {
        (k, i): row
        for k, i, row in json.loads(
            (s / "bound-reader-v1/parsed/requests.json").read_text()
        )
    }
    stats = Counter()
    actions = s / "action-rows-v1/main/actions.jsonl"
    with actions.open() as f:
        # The native action export is in its own history order.
        offsets = {}
        while True:
            offset = f.tell()
            line = f.readline()
            if not line:
                break
            offsets[json.loads(line)["scope"]] = offset
        with (s / "field-observations-v1/final/fields.jsonl").open() as g:
            for graph in map(json.loads, g):
                k = graph["scope"]
                file = k + ".json"
                r = FieldReader(s / "chain-reader-v1/final/chains", graph)
                raw = json.loads((out / "input" / file).read_text())
                f.seek(offsets.pop(k))
                data = json.loads(f.readline())
                assert data["scope"] == k
                units = json.loads(
                    (s / "mention-units-v1/projected" / file).read_text()
                )["rows"]
                prior = json.loads(
                    (s / "bound-reader-v1/replay/bound" / file).read_text()
                )
                assert r.keys == [u["id"] for u in raw["reports"]]
                bank = [
                    keys(u["text"], units[u["id"]]["parts"], data["spans"][u["id"]])
                    for u in raw["reports"]
                ]
                signatures = [[x[j] for x in bank] for j in (0, 1)]
                with np.load(base / "final/orders" / (k + ".npz")) as old:
                    assert np.array_equal(r.orders["walk"], old["walk"])
                    r.orders["mention"] = old["mention"]
                for arm in ARMS[2:]:
                    r.orders[arm] = np.empty_like(r.orders["walk"])
                records = []
                for qi, (q, old) in enumerate(
                    zip(raw["questions"], prior["answers"], strict=True)
                ):
                    ts = syntax.pop((k, qi))
                    text = q["text"]
                    terms = {w for check in parts(text, ts) for _, _, w in check}
                    special = terms & {
                        text[a : a + b].casefold()
                        for a, b, _, p, *_ in ts
                        if p in {"PROPN", "NUM"}
                    }
                    w = r.orders["walk"][qi]
                    m = r.orders["mention"][qi]
                    seed = m[:192].tolist()
                    qa = {"decision": None, "fields": {}, "flags": {}}
                    assert np.array_equal(w[:24], m[:24])
                    for arm, sig in zip(("literal", "shape"), signatures, strict=True):
                        read, repeats = delay(seed, sig)
                        r.orders[arm][qi] = permute(read, m)
                        early = set(repeats) & set(seed[:96])
                        stats[arm + "_affected"] += bool(early)
                        stats[arm + "_repeats"] += len(early)
                    r.orders["detail"][qi] = permute(details(seed, bank, terms), m)
                    injected = [
                        j
                        for p, j in enumerate(seed)
                        for _ in range(2 if p >= 24 and p % 3 == 0 else 1)
                    ]
                    restored, _ = delay(injected, signatures[0])
                    stats.update(
                        n=1,
                        injected_unique=len(set(injected[:96])),
                        restored_unique=len(set(restored[:96])),
                        literal_eligible=sum(bool(signatures[0][i]) for i in seed[:96]),
                    )
                    cache = {tuple(w[:96]): old["ranking"]["bound"]}
                    for arm in ARMS:
                        seq = r.orders[arm][qi]
                        assert np.array_equal(w[:24], seq[:24]) and np.array_equal(
                            np.sort(seq), np.arange(len(w))
                        )
                        page = tuple(seq[:96])
                        if page not in cache:
                            hit = r.fetch(qi, count=96, arm=arm)
                            assert hit["decision"] is None
                            cache[page] = rank(
                                old["request"], hit, graph["values"], prior["frames"]
                            )["ranking"]["bound"]
                        qa["fields"][arm] = cache[page]
                        qa["flags"][arm] = warnings(
                            terms, special, [bank[i][3] for i in page]
                        )
                    qa["flags"]["whole"] = warnings(
                        terms, special, [x[3] for x in bank]
                    )
                    records.append(qa)
                (orders / file).write_text(
                    json.dumps(records, sort_keys=True, separators=(",", ":"))
                )
                np.savez(orders / (k + ".npz"), **{a: r.orders[a] for a in ARMS})
                print(k, flush=True)
    assert not offsets and not syntax and stats["n"] == 2000
    save(out / "duplicates.csv", [dict(stats)])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
