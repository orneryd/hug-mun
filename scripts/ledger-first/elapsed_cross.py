"""Separate query endpoints before ranking recombinations. No access to references."""

import json
import sys
from pathlib import Path

from clauses import csv_rows
from date_links import Link
from date_links_trial import METHODS, NAME
from elapsed import representatives
from elapsed_trial import STUDY_ID, clocks
from event_year import consensus, inspect
from event_year_trial import walk
from identity_slots_dates import verify
from measure import save, sha
from reader import load
from recursive_reports import READERS, STUDY
from report_answers import prepare
from witness_gate import role

CROSS = STUDY_ID + "/cross"


def combinations(first, qwen):
    l, r = first
    u, v = qwen
    return list(
        dict.fromkeys(
            (x, y) for x, y in ((l, r), (u, v), (l, v), (u, r)) if x and y and x != y
        )
    )


def handles(p):
    return tuple(
        (int(p[x]), int(p[y])) if int(p[x]) and int(p[y]) else None
        for x, y in zip("ab", "ij", strict=True)
    )


def predict(s, notes, prior, root, lab):
    verify(notes, root, "seal.csv", NAME)
    verify(notes, lab, "seal.csv", STUDY_ID)
    dest = lab / "cross"
    dest.mkdir()
    clocks(notes, root, dest, [])
    assert sha(dest / "police.csv") == sha(lab / "police.csv")
    picks = {
        (r["name"], r["arm"], r["method"]): handles(r)
        for r in csv_rows(root / "picks.csv")
        if r["policy"] == "disjoint"
    }
    fields = {
        (scope, t, a, b): [Link(*x) for x in xs]
        for scope, t, a, b, xs in load(root / "links.json")
    }
    paths = {}
    ids = {}
    outcomes = []
    checks = []
    for n, arm, bank, targets, _, _ in prepare(s, notes, prior, STUDY, READERS):
        methods = [picks.pop((n, arm, m)) for m in METHODS]
        candidates = combinations(*methods)
        checks.append([methods, candidates])
        rows = []
        for k, pair in enumerate(candidates):
            ok = 0
            stamps = []
            for (a, i), target in zip(pair, targets, strict=True):
                x = bank[a - 1]
                stamps.append(tuple(x["dates"][i - 1]))
                if len(x["dates"]) == 1:
                    ok += inspect(bank, a - 1, target)[0] in (
                        "accepted",
                        "partial",
                        "anchored",
                    )
                else:
                    link = fields[n.rsplit("-", 1)[0], x["turn"], x["start"], x["end"]][
                        i - 1
                    ]
                    ok += bool(target and link.kind == role(target) and not link.risk)
            key = tuple(stamps)
            if key not in ids:
                ids[key] = len(paths)
                paths[ids[key]] = representatives(*key)
            votes = sum(
                x == y for other in methods for x, y in zip(pair, other, strict=True)
            )
            rows.append(
                {
                    "name": n,
                    "arm": arm,
                    "original": int(pair in methods),
                    "first": int(pair == methods[0]),
                    "qwen": int(pair == methods[1]),
                    "a": pair[0][0],
                    "i": pair[0][1],
                    "b": pair[1][0],
                    "j": pair[1][1],
                    "eligible": ok,
                    "votes": votes,
                    "case": ids[key],
                    "full": int(all(d[0] for d in stamps)),
                }
            )
        ranked = sorted(rows, key=lambda x: (-x["eligible"], -x["votes"]))
        for pos, r in enumerate(ranked, 1):
            outcomes.append({**r, "rank": pos})
    assert not picks and len(checks) == 400
    values = walk(prior, dest, paths)
    for r in outcomes:
        days = sorted(set(values[r["case"]]))
        r["gaps"] = " ".join(map(str, days))
        gap = consensus([x for x in days if x <= 90 or r["full"]])
        r["d90"] = gap if gap is not None else "U"
    (dest / "checks.json").write_text(json.dumps(checks))
    save(dest / "candidates.csv", outcomes)
    save(
        dest / "seal.csv",
        [
            {"file": f, "sha256": sha(dest / f)}
            for f in (
                "candidates.csv",
                "chain.csv",
                "arcs.csv",
                "dated.csv",
                "checks.json",
                "police.csv",
            )
        ],
    )
    print(len(outcomes), "candidate pairs")


if __name__ == "__main__":
    predict(*map(Path, sys.argv[1:]))
