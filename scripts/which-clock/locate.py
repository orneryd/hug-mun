"""Compare first, strongest and last topical witnesses. No new answers."""

import sys
from collections import Counter, defaultdict
from itertools import pairwise
from pathlib import Path

from clauses import csv_rows
from identity_slots_dates import verify
from line_evidence_audit import words
from measure import save, sha
from packet import bank_for, checks
from reader import load
from repeat import unpack
from timeline_axes import keywords


def windows(view):
    units = defaultdict(dict)
    for k, rows in view.items():
        i = int(k[1:])
        parts = [keywords(x[2]) for x in rows]
        units["statement"][i] = parts
        units["neighbors"][i] = parts + [a | b for a, b in pairwise(parts)]
        units["turn"][i] = [set().union(*parts)]
    return units


def choose(units, subject):
    terms = words(subject)
    scores = {
        k: max((len(t & terms) for t in parts), default=0) for k, parts in units.items()
    }
    keep = [k for k, n in scores.items() if n >= max(2, (len(terms) + 1) // 2)]
    if not keep:
        return {"first": None, "best": None, "last": None}
    return {
        "first": min(keep),
        "best": min(keep, key=lambda k: (-scores[k], k)),
        "last": max(keep),
    }


def freeze(s, prior, notes, saved, out):
    verify(notes, prior, "seal.csv", "preserve-paths")
    verify(notes, saved / "ground", "inputs.csv", "event-equivalence/ground")
    texts = load(saved / "ground/text.json")
    subjects = defaultdict(dict)
    for r in load(saved / "ground/rows.json"):
        subjects[r["name"]][r["i"]] = texts[r["ab"]][1]
    graphs, _ = checks(notes)
    rows = []
    for path in sorted((prior / "pack").glob("*.json")):
        bank = bank_for(s / "event-spans-v1", path.stem, graphs[path.stem])
        for name, rec in load(path).items():
            if name not in subjects:
                continue
            for arm in ("Pair", "prior", "flat"):
                view = unpack(bank, rec[arm])[2]
                for mode, units in windows(view).items():
                    for i, t in subjects[name].items():
                        rows.append(
                            dict(name=name, i=i, arm=arm, mode=mode, **choose(units, t))
                        )
    save(out / "predictions.csv", rows)
    save(
        out / "pred-seal.csv",
        [{"file": "predictions.csv", "sha256": sha(out / "predictions.csv")}],
    )


def score(s, prior, notes, out):
    from equivalence_score import historic
    from role_match_score import records

    assert sha(out / "predictions.csv") == csv_rows(out / "pred-seal.csv")[0]["sha256"]
    labels, _ = historic(s, notes)
    positives = defaultdict(dict)
    for (name, i, j), (yes, _) in labels.items():
        if yes:
            positives[name][i] = j
    assert sum(map(len, positives.values())) == 198
    picks = {
        (r["name"], int(r["i"]), r["arm"], r["mode"]): r
        for r in csv_rows(out / "predictions.csv")
    }
    totals = defaultdict(Counter)
    detail = []
    last = None
    for n, _, width, _, _, bank, _, groups, ref in records(
        s, s / "event-spans-v1", s / "selective-open-v1/trial"
    ):
        if width != 192 or groups is None:
            continue
        scope = n.rsplit("-", 1)[0]
        if last != scope:
            last = scope
            pack = load(prior / "pack" / (scope + ".json"))
        cited = {int(opt[0][1:]) for g in groups for opt in g if len(opt) == 1}
        for arm in ("Pair", "prior", "flat"):
            view = unpack(bank, pack[n][arm])[2]
            units = windows(view)
            valid = []
            for t in ref:
                w = words(t)
                valid.append(
                    {
                        k
                        for k, parts in units["statement"].items()
                        if k in cited
                        and any(len(w & p) >= max(2, (len(w) + 1) // 2) for p in parts)
                    }
                )
            for mode, u in units.items():
                oracle = [choose(u, t) for t in ref]
                for how in ("first", "best", "last"):
                    c = totals[arm, mode, how]
                    pair = [(a[how], b[how]) for a, b in pairwise(oracle)]
                    c["adjacent"] += len(pair)
                    c["ordered"] += sum(
                        a in cited and b in cited and a < b for a, b in pair
                    )
                    c["complete"] += int(
                        all(a in cited and b in cited and a < b for a, b in pair)
                    )
                    selected = cited_hits = hits = 0
                    for i, j in positives[n].items():
                        proposal = picks.get((n, i, arm, mode), {}).get(how)
                        if proposal:
                            selected += 1
                            cited_hits += int(int(proposal) in cited)
                            hits += int(int(proposal) in valid[j])
                    c.update(
                        lines=len(positives[n]),
                        selected=selected,
                        cited=cited_hits,
                        strict=hits,
                    )
                    detail.append(
                        {"name": n, "arm": arm, "mode": mode, "rule": how, "hits": hits}
                    )
    assert all(c["lines"] == 198 and c["adjacent"] == 1336 for c in totals.values())
    save(
        out / "localization.csv",
        [dict(arm=a, mode=m, rule=h, **c) for (a, m, h), c in totals.items()],
    )
    save(out / "detail.csv", detail)


if __name__ == "__main__":
    s, prior, notes, saved, out = map(Path, sys.argv[1:])
    freeze(s, prior, notes, saved, out)
    score(s, prior, notes, out)
