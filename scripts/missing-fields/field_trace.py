"""Exploratory diagnosis using a sealed candidate generator and original citations."""

import sys
from collections import Counter
from pathlib import Path

import numpy as np
from clauses import csv_rows
from identity_slots_dates import verify
from measure import save
from prewrite import encode
from reader import load
from role_match_score import records
from source_inventory import vocab
from timeline_axes import keywords
from window_pack import matrix

from fields import MODES, cues, expand, propose, request, study
from score_fields import digits, target, values


def trace(s, notes, prior, out):
    verify(notes, out, "seal.csv", study(out))
    verify(notes, prior, "input-seal.csv", "assertion-links")
    root = out.parent if out.name == "guard" else out
    if root != out:
        verify(notes, root, "seal.csv", "missing-fields")
    paths = {r["name"]: r for r in csv_rows(root / "paths.csv")}
    if root != out:
        for item in csv_rows(out / "costs.csv"):
            log = paths[item["name"]]
            mode = item["method"]
            assert log[mode + "_used"] == item["input"]
            log[mode + "_used"] = item["accepted"]
            log[mode + "_chars"] = item["chars"]
    last = None
    counters = Counter()
    excluded = Counter(
        dict.fromkeys(
            (
                "no_request",
                "wrong_cue",
                "already_shown",
                "length",
                "no_terms",
                "competition",
            ),
            0,
        )
    )
    rows = []
    for name, cat, width, status, refs, bank, _, _, ref in records(
        s, s / "event-spans-v1", s / "selective-open-v1/trial"
    ):
        if width != 192:
            continue
        scope, n = name.rsplit("-", 1)
        if scope != last:
            last = scope
            packs = load(out / "pack" / (scope + ".json"))
            links = load(prior / "links" / (scope + ".json"))
            assert list(links) == list(bank)
            blind = load(s / "beam-m3-2026-12-17/data" / scope / "blind.json")
            _, idf = vocab(bank)
            index = {k: i for i, k in enumerate(bank)}
            with np.load(matrix(s, scope)) as mat:
                a = mat["a"]
                sims = a[-20:] @ a[:-20].T
        log = paths.pop(name)
        counters["questions"] += 1
        counters["requested"] += bool(log["request"])
        counters["with_offer"] += int(log["offers"]) > 0
        for field in (
            "offers",
            "groups",
            "different_neighbor",
            "different_shuffle",
            *MODES,
        ):
            counters[field] += int(log[field])
        for m in MODES:
            counters[m + "_used"] += int(log[m + "_used"])
            counters[m + "_changed"] += packs[name][m] != packs[name]["linked"]
            counters[m + "_max"] = max(counters[m + "_max"], int(log[m + "_chars"]))
        if status != "valid":
            continue
        q = blind[int(n) - 1]["question"]
        expected = target(ref, q, values(bank, refs))
        if not expected:
            continue
        old = packs[name]["linked"]
        _, view = encode(bank, old)
        _, final = encode(bank, packs[name]["Pair"])
        shown = {(k, j) for k, j, _, _ in old}
        priority = {k: round(float(sims[int(n) - 1, index[k]]), 6) for k in view}
        edges = expand(bank, links, old) if out.name == "source" else links
        possible = propose(bank, edges, old, request(q), keywords(q), idf, priority)
        assert len(possible) == int(log["offers"])
        represented = refs & view.keys()
        initial = values(view, represented) & expected
        after = values(final, represented) & expected
        missing = expected - initial
        inside = missing & values(bank, represented)
        connected = set()
        shown_cues = {(k, j): cues(bank[k][j][2][x:y]) for k, j, x, y in old}
        requested = request(q)
        typed, fresh, short, usable = set(), set(), set(), set()
        offered = set()
        for k in represented:
            for j, i, *_ in edges[k]:
                if ((k, j) in shown) != ((k, i) in shown):
                    a, b = (j, i) if (k, j) in shown else (i, j)
                    left, right = bank[k][a][2], bank[k][b][2]
                    numbers = digits(left) | digits(right)
                    connected.update(numbers)
                    roles = requested & cues(right)
                    if not roles:
                        continue
                    typed.update(numbers)
                    if not roles - shown_cues[k, a]:
                        continue
                    fresh.update(numbers)
                    if max(len(left), len(right)) > 480:
                        continue
                    short.update(numbers)
                    if keywords(left) and keywords(right):
                        usable.update(numbers)
            if k in possible:
                for j in possible[k][:2]:
                    offered.update(digits(bank[k][j][2]))
        assert (
            after - initial <= offered <= usable <= short <= fresh <= typed <= connected
        )
        excluded["no_request" if not requested else "wrong_cue"] += len(
            (inside & connected) - typed
        )
        excluded["already_shown"] += len((inside & typed) - fresh)
        excluded["length"] += len((inside & fresh) - short)
        excluded["no_terms"] += len((inside & short) - usable)
        excluded["competition"] += len((inside & usable) - offered)
        rows.append(
            {
                "name": name,
                "category": cat,
                "missing": len(missing),
                "absent_report": len(missing - inside),
                "no_link": len(inside - connected),
                "not_offered": len((inside & connected) - offered),
                "not_read": len((missing & offered) - after),
                "gained": len(after - initial),
                "lost": len(initial - after),
            }
        )
    assert not paths
    totals = Counter()
    for r in rows:
        assert (
            sum(
                r[k]
                for k in (
                    "absent_report",
                    "no_link",
                    "not_offered",
                    "not_read",
                    "gained",
                )
            )
            == r["missing"]
        )
        totals.update({k: v for k, v in r.items() if isinstance(v, int)})
    save(out / "stages.csv", rows)
    save(out / "loss.csv", [dict(totals)])
    if out.name == "source":
        assert sum(excluded.values()) == totals["not_offered"]
        save(out / "filters.csv", [dict(excluded)])
    save(out / "usage.csv", [dict(counters)])


if __name__ == "__main__":
    trace(*map(Path, sys.argv[1:]))
