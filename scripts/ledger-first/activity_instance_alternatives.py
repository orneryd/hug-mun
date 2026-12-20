"""Let a retrieval candidate keep multiple date readings. No new answer authority."""

import sys
from collections import defaultdict
from itertools import product
from pathlib import Path

from activity_instance import mask
from activity_instance_trial import ID
from clauses import csv_rows
from date_links import Link, scores
from date_links_trial import NAME
from elapsed_cross import handles
from identity_slots_dates import verify
from independent_search import terms
from measure import save, sha
from reader import load
from recursive_reports import READERS, STUDY
from report_answers import prepare


def readings(scope, bank, indices, target, vote, fields):
    want = set(terms(mask(target)))
    result = {}
    for rank, idx in enumerate(indices):
        x = bank[idx]
        body = x["text"]
        overlap = want & set(terms(mask(body)))
        score = (
            1 / (1 + rank) + 0.6 * (idx + 1 == vote) + len(overlap) / max(1, len(want))
        )
        weights = (
            [1]
            if len(x["dates"]) == 1
            else scores(body, fields[scope, x["turn"], x["start"], x["end"]], target)
        )
        assert len(weights) == len(x["dates"])
        for j, w in enumerate(weights, 1):
            result[idx + 1, j] = score + 0.3 * w / max(1, max(weights))
    return result


def select(left, right, wide, resolved):
    def weight(pair):
        a, b = left[pair[0]], right[pair[1]]
        return a + b + min(a, b)

    pool = [(a, b) for a, b in product(left, right) if a != b]
    ordered = sorted(pool, key=weight, reverse=True)
    restricted = [p for p in ordered if p in resolved][:2]
    late = ordered[:2]
    assert set(wide) <= resolved <= set(pool)
    return restricted, late, list(dict.fromkeys(wide[:1] + late))[:2]


def predict(s, notes, prior, root, lab):
    verify(notes, lab, "seal.csv", ID)
    verify(notes, root, "seal.csv", NAME)
    assert sha(prior / "fragments.csv") == sha(notes / STUDY / "fragments.csv")
    pool = {
        (r["report"], r["cut"]): set(r["pool"].split())
        for r in csv_rows(prior / "fragments.csv")
    }
    pairs = []
    for r in csv_rows(lab / "pairs.csv"):
        left, right = [pool[r[x], r["cut"]] for x in "ab"]
        shared = bool(left & right) and r["relay"] == "0"
        pairs.append(
            {**r, "overlap": int(shared), "both": int(shared and int(r["words"]))}
        )
    save(lab / "alternatives.csv", pairs)
    fields = {
        (k, t, a, b): [Link(*x) for x in xs]
        for k, t, a, b, xs in load(root / "links.json")
    }
    votes = {
        (r["name"], r["arm"]): [int(r[k]) for k in "ab"]
        for r in csv_rows(root / "picks.csv")
        if r["method"] == "qwen" and r["policy"] == "disjoint"
    }
    wide = defaultdict(dict)
    resolved = defaultdict(set)
    for r in csv_rows(lab / "options.csv"):
        resolved[r["name"], r["arm"]].add(handles(r))
        if int(r["wide"]):
            wide[r["name"], r["arm"]][int(r["wide"])] = handles(r)
    rows = []
    for n, arm, bank, targets, lists, _ in prepare(s, notes, prior, STUDY, READERS):
        sides = [
            readings(n.rsplit("-", 1)[0], bank, indices, t, v, fields)
            for indices, t, v in zip(lists, targets, votes.pop((n, arm)), strict=True)
        ]
        base = [p for _, p in sorted(wide[n, arm].items())]
        restricted, late, combined = select(*sides, base, resolved[n, arm])
        for mode, selected in (
            ("wide", base),
            ("late", late),
            ("combined", combined),
            ("restricted", restricted),
        ):
            for pos in (0, 1):
                (a, i), (b, j) = (
                    selected[pos] if pos < len(selected) else ((0, 0), (0, 0))
                )
                rows.append(
                    {
                        "name": n,
                        "arm": arm,
                        "mode": mode,
                        "rank": pos + 1,
                        "a": a,
                        "i": i,
                        "b": b,
                        "j": j,
                    }
                )
    assert len(rows) == 3200 and not votes
    save(lab / "restricted.csv", [r for r in rows if r["mode"] == "restricted"])
    save(
        lab / "control-seal.csv",
        [{"file": "restricted.csv", "sha256": sha(lab / "restricted.csv")}],
    )
    save(lab / "late.csv", [r for r in rows if r["mode"] != "restricted"])
    save(
        lab / "late-seal.csv",
        [{"file": f, "sha256": sha(lab / f)} for f in ("late.csv", "alternatives.csv")],
    )


if __name__ == "__main__":
    predict(*map(Path, sys.argv[1:]))
