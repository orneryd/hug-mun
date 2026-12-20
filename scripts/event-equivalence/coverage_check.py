"""Exploratory reordering. Open scores only after sealing all candidate selections."""

import sys
from collections import defaultdict
from pathlib import Path

from clauses import csv_rows
from identity_slots_dates import verify
from intact_score import paired
from joint_assignment_citations import measure
from measure import save
from reader import load
from repeat import unpack
from role_match_score import records
from timeline_axes import keywords


def alternatives(candidates):
    ranked = sorted(range(len(candidates)), key=lambda i: -candidates[i][0])
    checked = [i for i in ranked if not candidates[i][1]]
    fused = max(ranked, key=lambda i: 1 / (60 + 1 + i) + 1 / (60 + 1 + ranked.index(i)))
    return {
        "lexical": 0,
        "cosine": ranked[0],
        "veto": checked[0] if checked else 0,
        "fusion": fused,
        "fallback": int(not checked),
    }


def predict(notes, out):
    folder = out / "ground"
    for filename in ("inputs.csv", "seal.csv"):
        verify(notes, folder, filename, "event-equivalence/ground")
    scores = load(folder / "cosine.json")
    by = defaultdict(list)
    for pred, r in zip(
        csv_rows(folder / "predictions.csv"), load(folder / "rows.json"), strict=True
    ):
        k = (r["name"], r["i"], r["arm"])
        assert r["rank"] == len(by[k])
        assert (pred["name"], int(pred["i"]), pred["arm"]) == k
        value = scores[r["ab"]]
        by[k].append(
            (value if value is not None else -2, bool(pred["veto"]) or value is None)
        )
    save(
        out / "choice.csv",
        [
            {"name": name, "i": i, "arm": arm, **alternatives(part)}
            for (name, i, arm), part in by.items()
        ],
    )


def evaluate(s, notes, prior, out):
    verify(notes, prior, "seal.csv", "chain-gaps")
    verify(notes, out, "choice-seal.csv", "event-equivalence")
    rows = load(out / "ground/rows.json")
    candidates = defaultdict(list)
    for r in rows:
        candidates[r["name"], r["i"], r["arm"]].append((r["turn"], r["span"]))
    labels = defaultdict(dict)
    for r in csv_rows(out / "matched.csv"):
        labels[r["name"]][int(r["i"])] = int(r["j"])
    choices = {
        (r["name"], int(r["i"]), r["arm"]): r for r in csv_rows(out / "choice.csv")
    }
    detail = []
    last = None
    for name, _, width, _, _, bank, _, groups, ref in records(
        s, s / "event-spans-v1", s / "selective-open-v1/trial"
    ):
        if width != 192 or groups is None:
            continue
        scope = name.rsplit("-", 1)[0]
        if scope != last:
            pages = load(prior / "pack" / (scope + ".json"))
            last = scope
        cited = {k for g in groups for opt in g for k in opt}
        for arm in ("prior", "direct"):
            view = unpack(bank, pages[name][arm])[2]
            full = {k: [keywords(x[2]) for x in view[k]] for k in cited & view.keys()}
            for i, j in labels[name].items():
                key = (name, i, arm)
                valid = [
                    measure(groups, [ref[j]], {k: [keywords(bank[k][idx][2])]}, True)[1]
                    for k, idx in candidates[key]
                ]
                entire = measure(groups, [ref[j]], full, True)[1]
                assert max(valid) <= entire
                choice = choices[key]
                detail.append(
                    {
                        "name": name,
                        "line": i,
                        "arm": arm,
                        "full": entire,
                        "four": max(valid),
                        **{
                            m: valid[int(choice[m])]
                            for m in ("lexical", "cosine", "veto", "fusion")
                        },
                    }
                )
    assert len(detail) == 396
    save(out / "retrieval.csv", detail)
    summary = []
    for arm in ("prior", "direct"):
        part = [r for r in detail if r["arm"] == arm]
        for method in ("lexical", "cosine", "veto", "fusion", "four", "full"):
            pairs = {
                (r["name"] + "." + str(r["line"])): (r["lexical"], r[method])
                for r in part
            }
            summary.append(
                {
                    "arm": arm,
                    "method": method,
                    "hits": sum(r[method] for r in part),
                    **paired(pairs),
                }
            )
    save(out / "coverage.csv", summary)


if __name__ == "__main__":
    {"predict": predict, "evaluate": evaluate}[sys.argv[1]](*map(Path, sys.argv[2:]))
