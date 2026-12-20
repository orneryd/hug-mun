"""Diagnostic only. Never send expected answers or chosen citations to retrieval."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from activity import candidates
from clauses import csv_rows
from grade_measures import observed, occurrences, tokens
from identity_slots_dates import verify
from measure import save
from measured_spans import topics
from reader import load
from role_match_score import records
from source_inventory import vocab
from window_pack import matrix

from reading import LIMIT, cost, unpack_page


def audit(s, notes, prior, out):
    study = out / "space"
    verify(notes, study, "seal.csv", "source-space")
    verify(notes, out / "extra", "seal.csv", "source-space/extra")
    failures = Counter()
    verify(notes, out, "inventory.csv", "measure-paths")
    verify(notes, prior, "input-seal.csv", "assertion-links")
    methods = ("source", "Pair", "fixed", "lines", "both")
    logs = {r["name"]: r for r in csv_rows(out / "paths.csv")}
    expected = {
        (r["name"], r["method"]): int(r["found"])
        for r in csv_rows(study / "bound-detail.csv")
        if r["version"] == "original" and r["method"] in methods
    }
    final = {
        r["name"]: int(r["found"])
        for r in csv_rows(out / "extra/bound-detail.csv")
        if r["version"] == "original" and r["method"] == "Pair"
    }
    winner = load(out / "winners.json")
    base = s / "event-spans-v1"
    last = None
    counts = defaultdict(Counter)
    for name, _, width, _, refs, bank, _, _, ref in records(
        s, base, s / "selective-open-v1/trial"
    ):
        if width != 192 or (name, "source") not in expected:
            continue
        scope, n = name.rsplit("-", 1)
        if scope != last:
            path = scope + ".json"
            blind = load(s / "beam-m3-2026-12-17/data" / scope / "blind.json")
            obs = load(out / "observations" / path)
            links = load(prior / "links" / path)
            cases = load(study / "pack" / path)
            expanded = load(out / "extra/pack" / path)
            idx = {k: i for i, k in enumerate(bank)}
            _, idf = vocab(bank)
            with np.load(matrix(s, scope)) as data:
                vec = data["a"]
                sims = vec[-20:] @ vec[:-20].T
            last = scope
        page = cases[name]
        q = blind[int(n) - 1]["question"]
        evidence = list(occurrences(bank, obs, refs))
        target = (tokens(ref) - tokens([q])) & {r[0] for r in evidence}
        hits = {}
        for m in methods:
            hits[m] = (
                observed(evidence, unpack_page(bank, page[m])[2], topics(q))[0] & target
            )
            assert len(hits[m]) == expected.pop((name, m))
        assert (
            hits["source"] <= hits["Pair"]
            and hits["source"] <= hits["fixed"] <= hits["lines"] <= hits["both"]
        )
        delivered = (
            observed(evidence, unpack_page(bank, expanded[name]["Pair"])[2], topics(q))[
                0
            ]
            & target
        )
        assert hits["both"] <= delivered and len(delivered) == final.pop(name)
        missing = target - hits["source"]
        if not missing:
            continue
        old = page["linked"]
        view = unpack_page(bank, old)[2]
        priority = {k: round(float(sims[int(n) - 1, idx[k]]), 6) for k in view}
        options = candidates(bank, links, obs, old, q, idf, priority)
        assert len(options) == int(logs[name]["offers"])
        pairs = [[k, c[0], c[1]] for k, c in options.items()]
        assert all(p in pairs for p in winner[name]["Pair"])
        existing = {(k, j): b - a for k, j, a, b in page["both"]["rows"]}
        available = LIMIT - unpack_page(bank, page["both"])[0]
        for key in missing:
            possible = []
            for k, a, b in pairs:
                if k in refs and any(
                    (u, v) == key for j in (a, b) for _, _, u, v, _ in obs[k][j]
                ):
                    possible.append([k, a, b])
            won = any(p in winner[name]["Pair"] for p in possible)
            stage = (
                "budget"
                if won
                else "ranking_or_no_path"
                if possible
                else "not_offered"
                if any(row[0] == key and row[1] in view for row in evidence)
                else "report_absent"
            )
            c = counts[stage]
            c["misses"] += 1
            c["expanded"] += int(key in delivered)
            if key not in delivered:
                parts = {
                    (k, j)
                    for k in set(view) & set(refs)
                    for j, items in enumerate(obs[k])
                    if any((u, v) == key for _, _, u, v, _ in items)
                }
                if possible:
                    why = (
                        "anchor_absent"
                        if all((k, a) not in existing for k, a, b in possible)
                        else "pair_not_delivered"
                    )
                elif not parts:
                    why = "report_absent"
                elif all(len(bank[k][j][2]) > 480 for k, j in parts):
                    why = "over_480"
                elif any((k, j) in existing for k, j in parts):
                    why = "partial_assertion"
                elif any(k in options for k, j in parts):
                    why = "other_pair_in_report"
                else:
                    why = "no_report_offer"
                failures[why] += 1
            for m in methods[1:]:
                c[m] += int(key in hits[m])
            if key in hits["both"]:
                continue
            prices = []
            for k, a, b in possible:
                if (k, a) not in existing:
                    continue
                assert (k, b) not in existing
                prices.append(
                    len(bank[k][a][2])
                    - existing[k, a]
                    + len(bank[k][b][2])
                    + cost("lines", len(existing) + 1)
                    - cost("lines", len(existing))
                )
            if prices:
                c["individually_fit"] += int(min(prices) <= available)
                c["over_limit"] += int(min(prices) > available)
            else:
                c["unavailable"] += 1
    assert not expected and not final
    save(
        out / "extra/failures.csv",
        [{"reason": k, "targets": v} for k, v in sorted(failures.items())],
    )
    prior_totals = {
        r["stage"]: int(r["targets"])
        for r in csv_rows(notes / "measure-paths/residuals.csv")
        if r["stage"] not in ("visible", "recovered")
    }
    assert {k: v["misses"] for k, v in counts.items()} == prior_totals
    save(
        study / "residuals.csv",
        [
            {
                "stage": k,
                **{
                    a: counts[k][a]
                    for a in (
                        "misses",
                        "Pair",
                        "fixed",
                        "lines",
                        "both",
                        "expanded",
                        "individually_fit",
                        "over_limit",
                        "unavailable",
                    )
                },
            }
            for k in sorted(counts)
        ],
    )


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
