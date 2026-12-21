"""Read sealed native outputs, then open citation labels. No answer scoring."""

import ast
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from dialogue_pack import chats
from dual_pack import sources
from measure import save
from reader import load

from assess import frozen


def control(out):
    frames = load(out / "control/frames.json")
    votes = load(out / "control/votes.json")
    assert len(votes) == 2 * len(frames)
    rows = []
    for i, (case, target, match) in enumerate(frames):
        model = int(votes[i] == votes[i + len(frames)] == 0)
        rows.append(
            {
                "case": case,
                "expected": target,
                "exact": match,
                "nli": model,
                "both": match * model,
            }
        )
    save(out / "controls.csv", rows)


def evaluate(s, out):
    import json

    baseline = frozen(out, "answers")
    extra = [
        json.loads(line) for line in (out / "refill.jsonl").read_text().splitlines()
    ]
    assert len(extra) == len(baseline) == 100
    runs = {r["scope"]: r["answers"] for r in extra}
    totals = defaultdict(Counter)
    comparisons = defaultdict(lambda: defaultdict(Counter))
    for scope, turns, labels in chats(s, True):
        index = defaultdict(list)
        for i, t in enumerate(turns, 1):
            index[t["id"]].append(("u" if t["role"] == "user" else "a") + str(i))
        known = {x for v in index.values() for x in v if x.startswith("u")}
        tasks = [
            (cat, q) for cat, items in ast.literal_eval(labels).items() for q in items
        ]
        overlay = load(s / "event-spans-v1/corrected" / scope / "rubrics.json")
        other = [q for items in overlay.values() for q in items]
        for (cat, q), r, old, alt in zip(
            tasks, runs.pop(scope), baseline.pop(scope), other, strict=True
        ):
            assert q["question"] == alt["question"] and q.get(
                "source_chat_ids"
            ) == alt.get("source_chat_ids")
            _, refs = sources(q.get("source_chat_ids"), index)
            assert r["Wide"] == old["wide"]
            n = len(r["Wide"])
            for ids in r.values():
                assert (
                    len(set(ids)) == len(ids)
                    and set(ids) <= known
                    and ids[:n] == r["Wide"]
                )
            assert n <= len(r["More"]) <= len(r["Link"])
            r["MatchedLink"] = r["Link"][: len(r["More"])]
            for kind in ["Local", "GuidedLocal", "Broad"]:
                assert len(r[kind]) == len(r["Dense"])
                assert (
                    len(r[kind + "2"])
                    == len(r["Single2"])
                    == min(2 * len(r["Dense"]), len(known))
                )
                assert r[kind + "2"][: len(r["Dense"])] == r["Dense"]
            for group in (cat, "all", scope.split("-")[0]):
                for arm, ids in r.items():
                    c = totals[group, arm]
                    c["questions"] += 1
                    c["usable"] += bool(refs)
                    c["total"] += len(ids)
                    c["mean_fraction_sum"] += len(ids) / len(known)
                    c["full_scan"] += len(ids) == len(known)
                    c["citations"] += len(refs)
                    c["found"] += len(refs.intersection(ids))
                    c["complete"] += bool(refs and refs.issubset(ids))
                    c["unmatched"] += len(r["Link"]) - len(r["More"])
                for a, b in [
                    ("MatchedLink", "More"),
                    ("Deep", "Wide"),
                    ("DeepLink", "Deep"),
                    ("Link", "Wide"),
                    ("Dense", "Deep"),
                    ("Alternate", "Deep"),
                    ("Adjacent", "Deep"),
                    ("Local", "Dense"),
                    ("GuidedLocal", "Local"),
                    ("Broad", "Dense"),
                    ("Single2", "Dense"),
                    ("Local2", "Single2"),
                    ("GuidedLocal2", "Local2"),
                    ("Broad2", "Single2"),
                ]:
                    c = comparisons[group, a, b][scope]
                    x, y = refs.issubset(r[a]), refs.issubset(r[b])
                    c["usable"] += bool(refs)
                    c["gain"] += x and not y
                    c["loss"] += y and not x
    assert not runs and not baseline
    for c in totals.values():
        c["mean_fraction"] = round(c.pop("mean_fraction_sum") / c["questions"], 6)
    save(
        out / "next.csv",
        [
            {"group": group, "arm": arm, **vals}
            for (group, arm), vals in sorted(totals.items())
        ],
    )
    rows = []
    for (group, a, b), buckets in sorted(comparisons.items()):
        data = np.array(
            [[c[k] for k in ("usable", "gain", "loss")] for c in buckets.values()]
        )
        assert len(data) > 0
        usable, g, l = data.sum(axis=0)
        if usable == 0:
            continue
        sampled = data[
            np.random.default_rng(20261221).integers(len(data), size=(5000, len(data)))
        ].sum(axis=1)
        good = sampled[sampled[:, 0] > 0]
        lo, hi = np.quantile(
            100 * (good[:, 1] - good[:, 2]) / good[:, 0], [0.025, 0.975]
        )
        rows.append(
            {
                "group": group,
                "trial": a,
                "reference": b,
                "usable": usable,
                "gained": g,
                "lost": l,
                "pp": round(100 * (g - l) / usable, 3),
                "lo": round(lo, 3),
                "hi": round(hi, 3),
            }
        )
    save(out / "paired.csv", rows)


if __name__ == "__main__":
    dest = Path(sys.argv[2])
    control(dest)
    evaluate(Path(sys.argv[1]), dest)
