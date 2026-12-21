"""Paired scoring after both keys have been excluded from retrieval."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from dialogue_pack import chats
from dual_pack import flatten, sources
from measure import save
from reply_score import tables


def score(s, out):
    candidates = tables(out, "candidates.jsonl")
    mentions = {
        r["scope"]: r["rows"]
        for r in map(json.loads, (out / "mentions.jsonl").read_text().splitlines())
    }
    totals = defaultdict(Counter)
    diffs = defaultdict(lambda: defaultdict(Counter))
    for scope, turns, labels in chats(s, True):
        index = defaultdict(list)
        for i, t in enumerate(turns, 1):
            index[t["id"]].append(t["role"][0] + str(i))
        # Report return is a descriptor of the cited sources, used only after retrieval.
        returned = set()
        prev = {}
        for i, r in enumerate(mentions.pop(scope)):
            if r["strict"]:
                key = tuple(r["strict"])
                if key in prev and i > prev[key] + 1:
                    returned.add(r["id"])
                prev[key] = i
        corrected = json.loads(
            (s / "event-spans-v1/corrected" / scope / "rubrics.json").read_text()
        )
        tasks = [
            (cat, q, alt)
            for cat, qs in ast.literal_eval(labels).items()
            for q, alt in zip(qs, corrected[cat], strict=True)
        ]
        for (cat, q, alt), r in zip(tasks, candidates.pop(scope), strict=True):
            raw = q.get("source_chat_ids")
            assert q["question"] == alt["question"] and raw == alt.get(
                "source_chat_ids"
            )
            status, u = sources(raw, index)
            for arm, ids in r.items():
                full = arm.startswith("large_")
                base = "large_raw" if full else "global"
                refs = (
                    {index[z][0] for z in flatten(raw)}
                    if full and status == "nonuser"
                    else u
                )
                assert len(ids) == len(r[base])
                present = refs.intersection(ids)
                hit = bool(refs and present == refs)
                old = bool(refs and refs.issubset(r[base]))
                for group in (
                    "all",
                    cat,
                    scope.split("-")[0],
                    "return" if refs & returned else "no_return",
                ):
                    c = totals[group, arm]
                    c.update(
                        questions=1,
                        usable=int(bool(refs)),
                        addresses=len(ids),
                        citations=len(refs),
                        found=len(present),
                        complete=int(hit),
                        gained=int(hit and not old),
                        lost=int(old and not hit),
                    )
                    d = diffs[group, arm][scope]
                    d.update(n=int(bool(refs)), delta=int(hit) - int(old))
    assert not candidates and not mentions
    assert (
        totals["all", "raw"]["complete"] == 1156
        and totals["all", "global"]["complete"] == 1172
    )
    rows = []
    for (group, arm), c in sorted(totals.items()):
        x = np.array([[d["n"], d["delta"]] for d in diffs[group, arm].values()])
        lower = upper = ""
        if c["usable"]:
            samples = x[
                np.random.default_rng(20261221).integers(len(x), size=(5000, len(x)))
            ].sum(axis=1)
            n, net = samples[samples[:, 0] > 0].T
            lower, upper = np.round(np.quantile(100 * net / n, [0.025, 0.975]), 3)
        rows.append(
            {"group": group, "method": arm, **c, "low_pp": lower, "high_pp": upper}
        )
    save(out / "outcomes.csv", rows)


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
