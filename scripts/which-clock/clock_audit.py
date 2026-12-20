"""Post-selection audit only. The generated cards and answer keys stay private."""

import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from itertools import pairwise
from pathlib import Path

from clauses import csv_rows
from grade_gaps import metrics
from identity_slots_dates import verify
from line_evidence_audit import words
from measure import save, sha
from reader import load
from repeat import unpack
from role_match_score import records
from timeline_axes import keywords


def digest(key):
    return hashlib.sha256(("clock19/" + key).encode()).hexdigest()


def axis(q):
    for kind, pattern in [
        ("introduction", r"brought up|\bintroduced\b"),
        ("mention", r"\bmention(?:s|ed)\b"),
        ("discussion", r"discussions?|discussed"),
        ("focus", r"\bfocus\b.*\bconversations?\b"),
    ]:
        if re.search(pattern, q.lower()):
            return kind
    return "inspect"


def witnesses(view, ref, pool):
    terms = {}
    for k, rows in view.items():
        sets = [keywords(row[2]) for row in rows]
        terms[int(k[1:])] = [set().union(*sets)] if pool else sets
    for event in ref:
        w = words(event)
        n = max(2, (len(w) + 1) // 2)
        yield {i for i, parts in terms.items() if any(len(p & w) >= n for p in parts)}


def direction(a, b):
    if not a or not b:
        return "missing"
    f, r = min(a) < max(b), min(b) < max(a)
    if f and r:
        return "both"
    return "forward" if f else "reverse" if r else "shared"


def check(s, prior, notes, out):
    verify(notes, prior, "seal.csv", "preserve-paths")
    strata = {r["name"]: r["reason"] for r in csv_rows(notes / "chain-gaps/limits.csv")}
    checks = {
        (r["name"], r["method"]): int(r["order"])
        for r in csv_rows(prior / "timelines.csv")
    }
    ceilings = {
        r["name"]: int(r["order"])
        for r in csv_rows(prior / "ceilings.csv")
        if r["scope"] == "allCited"
    }
    rows = []
    candidates = defaultdict(list)
    last = None
    for name, _, width, _, _, bank, _, groups, ref in records(
        s, s / "event-spans-v1", s / "selective-open-v1/trial"
    ):
        if width != 192 or groups is None:
            continue
        scope, index = name.rsplit("-", 1)
        if last != scope:
            last = scope
            pack = load(prior / "pack" / (scope + ".json"))
            questions = load(s / "beam-m3-2026-12-17/data" / scope / "blind.json")
        q = questions[int(index) - 1]["question"]
        cited = {opt[0] for group in groups for opt in group if len(opt) == 1}
        for method in ("Pair", "flat", "prior", "allCited"):
            view = bank if method == "allCited" else unpack(bank, pack[name][method])[2]
            view = {k: view[k] for k in cited & view.keys()}
            base = metrics(groups, ref, view)["order"]
            assert base == (
                ceilings[name] if method == "allCited" else checks[name, method]
            )

            def flags(pool, view=view, ref=ref):
                return [
                    direction(a, b) for a, b in pairwise(witnesses(view, ref, pool))
                ]

            one = flags(False)
            many = flags(True)
            for j, (a, b) in enumerate(zip(one, many, strict=True)):
                rows.append(
                    {
                        "name": name,
                        "axis": axis(q),
                        "method": method,
                        "j": j,
                        "one": a,
                        "pooled": b,
                    }
                )
            if method != "allCited" or scope in {f"100K-{x:02}" for x in range(1, 5)}:
                continue
            keys = sorted(cited, key=lambda k: digest(name + "/" + k))
            turns = [" ".join(r[2] for r in view[k]) for k in keys]
            if sum(map(len, turns)) > 3500:
                continue
            j = min(
                range(len(one)),
                key=lambda p: (one[p] == "forward", digest(name + str(p))),
            )
            flip = int(digest(name + "/flip"), 16) % 2
            ab = ref[j : j + 2][:: 1 - 2 * flip]
            card = {"ab": ab, "turns": turns}
            private = {
                "name": name,
                "j": j,
                "flip": flip,
                "positions": [int(k[1:]) for k in keys],
            }
            candidates[strata[name]].append((digest(name), card, private))
    assert len(rows) == 4 * 1336
    save(out / "neighbors.csv", rows)
    selected = []
    for k in ("complete", "split_text", "missing_words", "discussion_order"):
        selected.extend(sorted(candidates[k])[:3])
    manifest = []
    key = {}
    for i, (h, card, private) in enumerate(
        sorted(selected, key=lambda x: digest(x[0])), 1
    ):
        body = json.dumps(card, ensure_ascii=False, sort_keys=True)
        path = out / f"{i:02}.json"
        path.write_text(body)
        manifest.append({"id": i, "signature": sha(path)})
        key[str(i)] = private
    save(out / "cards.csv", manifest)
    (out / "key.json").write_text(json.dumps(key))
    (out / "counts.json").write_text(
        json.dumps(Counter({k: len(v) for k, v in candidates.items()}))
    )


if __name__ == "__main__":
    check(*map(Path, sys.argv[1:]))
