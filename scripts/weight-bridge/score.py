"""Open reference keys only after all three model outputs have been frozen."""

import sys
from pathlib import Path

import numpy as np
from attach_score import compatible, reference
from clauses import csv_rows
from measure import save
from reader import load
from resolve_audit import labels


def interval(keys, changes):
    groups = {}
    for k, v in zip(keys, changes, strict=True):
        n = k.rsplit("-", 1)[0]
        groups.setdefault(n, []).append(v)
    arr = np.array([(sum(v), len(v)) for v in groups.values()])
    i = np.random.default_rng(20261221).integers(len(arr), size=(5000, len(arr)))
    counts = arr[i].sum(axis=1)
    return np.percentile(100 * counts[:, 0] / counts[:, 1], [2.5, 97.5]).round(2)


def score(s, notes, out):
    rows = {r["key"]: r for r in load(out / "panel.json")}
    assert len(rows) == 420
    stats = []
    picks = {}
    for model in ["base", "ternary", "hgrn"]:
        run = load(out / (model + ".json"))
        pred = run["predictions"]
        assert set(pred) == {k for k, r in rows.items() if r["ids"]}
        for task, subset in [
            ("beam", [k for k in pred if not k.startswith("r")]),
            ("reports", [k for k in pred if k.startswith("r")]),
        ]:
            stats.append(
                {
                    "model": model,
                    "task": task,
                    "nonempty": len(subset),
                    "legal_first": sum(pred[k]["free"] for k in subset),
                    "probe_tokens": run["stats"]["tokens"],
                    "probe_nll": round(run["stats"]["nll"], 4),
                }
            )
        for a in ["plain", "rrf", "linear", "index", "reverse"]:
            picks[model + "_" + a] = {
                k: pred[k]["picks"][a] if k in pred else 0 for k in rows
            }
    save(out / "checks.csv", stats)
    results = notes / "temporal-attention-dials/results"
    direct = {r["name"] + r["side"]: r for r in csv_rows(results / "native.csv")}
    direct.update(
        {
            r["report"]: r
            for r in csv_rows(results / "native-motion.csv")
            if r["cut"] == "arrival"
        }
    )
    for a in ("native", "stage2"):
        picks[a] = {k: int(r[a]) for k, r in direct.items()}
    picks["ungated"] = {
        (r["name"] if r["side"] == "arrival" else r["name"] + r["side"]): int(
            r["ungated"]
        )
        for r in csv_rows(results / "ablation.csv")
        if r["side"] != "final"
    }
    assert all(set(v) == set(rows) for v in picks.values())
    save(
        out / "choices.csv",
        [dict(key=k, **{a: v[k] for a, v in picks.items()}) for k in rows],
    )
    refs = {"r01": 1, "r05": 2, "r08": 3, "r10": 3}
    panel = [k for k in rows if k.startswith("r")]
    reports = []
    for cut in ("receipt", "final"):
        for a, values in picks.items():
            reports.append(
                {
                    "cut": cut,
                    "method": a,
                    "correct_movement": sum(values[k] == u for k, u in refs.items()),
                    "incorrect_movement": sum(
                        bool(values[k]) and values[k] != refs.get(k) for k in panel
                    ),
                    "abstained": sum(not values[k] for k in panel),
                    "missing_candidates": sum(not rows[k]["ids"] for k in panel),
                }
            )
    save(out / "fiction.csv", reports)
    gold = {"original": {}, "corrected": {}}
    for n, q, _, groups in labels(s / "beam-full-2026-12-17"):
        scope, j = n.rsplit("-", 1)
        alt = load(s / "event-spans-v1/corrected" / scope / "rubrics.json")[
            "temporal_reasoning"
        ][int(j) - 1]
        assert (
            alt["question"] == q["question"]
            and alt["source_chat_ids"] == q["source_chat_ids"]
        )
        if groups:
            for version, item in zip(gold, (q, alt), strict=True):
                for k, g, day in zip("ab", groups, reference(item), strict=True):
                    r = rows[n + k]
                    gold[version][n + k] = {
                        u
                        for u, (turn, *date) in zip(r["ids"], r["meta"], strict=True)
                        if turn in g and compatible(date, day)
                    }
    output = []
    comparisons = []
    for v, truth in gold.items():
        assert len(truth) == 390
        hit = {
            a: np.array([int(choices[k] in good) for k, good in truth.items()])
            for a, choices in picks.items()
        }
        hit["ceiling"] = np.array(list(map(bool, truth.values())), dtype=int)
        for model in ["base", "ternary", "hgrn"]:
            for ref in ["rrf", "linear"]:
                a = model + "_index"
                b = model + "_" + ref
                delta = hit[a] - hit[b]
                lo, hi = interval(truth, delta)
                comparisons.append(
                    {
                        "version": v,
                        "method": a,
                        "control": b,
                        "gained": sum(delta > 0),
                        "lost": sum(delta < 0),
                        "low_pp": lo,
                        "high_pp": hi,
                    }
                )
        for a, hits in hit.items():
            ref = a.split("_")[0] + "_plain" if "_" in a else "native"
            diff = hits - hit[ref]
            lo, hi = interval(truth, diff)
            output.append(
                {
                    "version": v,
                    "method": a,
                    "mapped": len(truth),
                    "sent": sum(bool(picks[a][k]) for k in truth) if a in picks else "",
                    "correct": sum(hits),
                    "pairs": sum(hits[::2] * hits[1::2]),
                    "control": ref,
                    "gained": sum(diff > 0),
                    "lost": sum(diff < 0),
                    "low_pp": lo,
                    "high_pp": hi,
                }
            )
    for r in csv_rows(results / "ablation-scores.csv"):
        assert (int(r["day"]), int(r["pairs"])) == next(
            (d["correct"], d["pairs"])
            for d in output
            if d["version"] == "original" and d["method"] == r["arm"]
        )
    save(out / "beam.csv", output)
    save(out / "contrasts.csv", comparisons)


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
