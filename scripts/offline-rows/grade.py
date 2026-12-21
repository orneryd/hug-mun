"""Recompute controls on the same native logits. Open both keys after prediction."""

import json
import runpy
import sys
from pathlib import Path

import numpy as np
from attach_score import compatible, reference
from measure import save
from resolve_audit import labels


def run(s, old, out):
    interval = runpy.run_path(
        str(Path(__file__).resolve().parents[1] / "weight-bridge/score.py")
    )["interval"]
    rows = {r["key"]: r for r in json.loads((old / "panel.json").read_text())}
    answers = {r["Key"]: r for r in json.loads((out / "answers.json").read_text())}
    assert (
        len(answers) == 363
        and len(rows) == 420
        and set(answers) == {k for k, r in rows.items() if r["ids"]}
    )
    arms = ["plain", "rrf", "linear", "trained"]
    picks = {}
    for k, r in rows.items():
        if not r["ids"]:
            picks[k] = dict.fromkeys(arms, 0)
            continue
        a = answers[k]
        x = np.asarray(r["scores"]).T
        scale = np.ptp(x, axis=1, keepdims=True)
        bias = 2 * (x - x.min(axis=1, keepdims=True)) / np.where(scale > 0, scale, 1)
        adjusted = np.pad(bias, ((1, 0), (0, 1))) + np.array(a["Logits"])
        decision = adjusted.argmax(axis=1)
        options = r["ids"] + [0]
        assert options[a["Picked"]] == options[decision[-1]]
        picks[k] = {arm: options[j] for arm, j in zip(arms, decision, strict=True)}
    save(out / "decisions.csv", [dict(key=k, **v) for k, v in picks.items()])
    gold = {}
    for n, q, _, groups in labels(s / "beam-full-2026-12-17"):
        scope, j = n.rsplit("-", 1)
        alt = json.loads(
            (s / "event-spans-v1/corrected" / scope / "rubrics.json").read_text()
        )["temporal_reasoning"][int(j) - 1]
        assert (
            q["question"] == alt["question"]
            and q["source_chat_ids"] == alt["source_chat_ids"]
            and reference(q) == reference(alt)
        )
        if not groups:
            continue
        for suffix, group, day in zip("ab", groups, reference(q), strict=True):
            key = n + suffix
            r = rows[key]
            gold[key] = {
                u
                for u, (turn, *d) in zip(r["ids"], r["meta"], strict=True)
                if turn in group and compatible(d, day)
            }
    assert len(gold) == 390
    results = []
    for arm in arms:
        hit = np.array([int(picks[k][arm] in g) for k, g in gold.items()])
        if arm == "plain":
            base = hit
        lo, hi = interval(gold, hit - base)
        results.append(
            {
                "arm": arm,
                "mapped": len(gold),
                "attempts": sum(bool(picks[k][arm]) for k in gold),
                "hits": sum(hit),
                "pairs": sum(hit[::2] * hit[1::2]),
                "gain": sum(hit > base),
                "loss": sum(hit < base),
                "low_pp": lo,
                "high_pp": hi,
            }
        )
    save(out / "beam.csv", results)
    ref = {"r01": 1, "r05": 2, "r08": 3, "r10": 3}
    results = []
    for cut in ("arrival", "final"):
        for arm in arms:
            y = {k: v[arm] for k, v in picks.items() if k.startswith("r")}
            results.append(
                {
                    "cut": cut,
                    "arm": arm,
                    "reports": len(y),
                    "correct": sum(y[k] == j for k, j in ref.items()),
                    "wrong": sum(bool(j) and j != ref.get(k) for k, j in y.items()),
                    "empty": sum(not rows[k]["ids"] for k in y),
                    "abstained": sum(not j for j in y.values()),
                }
            )
    save(out / "fiction.csv", results)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
