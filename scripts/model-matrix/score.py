"""Offline. Score every position, including malformed and abstaining answers."""

import itertools
import random
import re

from matrix import (
    ARMS,
    NAMES,
    OUT,
    QS,
    accept,
    histories,
    parse,
    read,
    regroup,
)

H = list(histories())


def lookup(rows):
    out = {}
    for h in H:
        answers = []
        for obj, day, at in QS:
            candidates = [
                (d, a, s)
                for owner, d, a, o, s, end in rows
                if h == owner and obj == o and d <= day and a <= at < end
            ]
            answers.append(max(candidates, default=(0, 0, "?"))[2])
        out[h] = "".join(answers)
    return out


def truth():
    labels = dict(
        zip(
            H,
            [s.split() for s in (OUT / "labels.txt").read_text().splitlines()],
            strict=True,
        )
    )
    assert all(
        len(v) == 8 and all(parse(t) is not None for t in v) for v in labels.values()
    )
    rows, held = accept(labels)
    assert not held
    gold = lookup(rows)
    assert list(gold.values()) == (OUT / "checks.txt").read_text().split(), gold
    return labels, gold


def match(s, key):
    return (
        [int(t == v) for t, v in zip(s, key)]
        if re.fullmatch("[BMWFO?]{6}", s)
        else [0] * 6
    )


def score(models):
    labels, gold = truth()
    stats = {}
    cells = []
    for w in models:
        pred = regroup(w)
        raw, held = accept(pred)
        ref = lookup(raw)
        counts = [
            sum(parse(a) == parse(b) for a, b in zip(pred[h], labels[h])) for h in H
        ]
        stats[w] = {
            "report": sum(counts),
            "by_history": counts,
            "accepted": len(raw),
            "held": len(held),
            "direct": sum(sum(match(ref[h], gold[h])) for h in H),
            "states": ref,
        }
        for r, arm in itertools.product(models, ARMS):
            out = dict(zip(H, read("answers.json")[f"{r}-{w}-{arm}"], strict=True))
            correct = [sum(match(out[h], gold[h])) for h in H]
            cells.append(
                {
                    "writer": w,
                    "reader": r,
                    "arm": arm,
                    "correct": sum(correct),
                    "by_history": correct,
                    "malformed": sum(
                        not re.fullmatch("[BMWFO?]{6}", v) for v in out.values()
                    ),
                    "faithful": sum(sum(match(out[h], ref[h])) for h in H),
                }
            )
    return stats, cells


def derive(cells, models):
    selector = {}

    def values(**kwargs):
        key = tuple((field, tuple(options)) for field, options in kwargs.items())
        if key not in selector:
            subset = [c for c in cells if all(c[k] in v for k, v in kwargs.items())]
            selector[key] = [
                100 * sum(c["by_history"][i] for c in subset) / (6 * len(subset))
                for i in range(len(H))
            ]
        return selector[key]

    def diff(x, y):
        return [a - b for a, b in zip(x, y)]

    rnd = random.Random(20261217)
    draws = [rnd.choices(range(len(H)), k=len(H)) for _ in range(10000)]

    def ci(x):
        dist = sorted(sum(x[i] for i in sample) / len(H) for sample in draws)
        return [round(v, 2) for v in (sum(x) / len(H), dist[249], dist[9749])]

    contrasts = {}
    for m in models:
        for side in ["reader", "writer"]:
            for arm in ARMS[1:]:
                contrasts[f"{side} {m} {arm}-raw"] = ci(
                    diff(
                        values(arm=[arm], **{side: [m]}),
                        values(arm=["raw"], **{side: [m]}),
                    )
                )
        if m == "qwen":
            continue
        effects = []
        for side in ["reader", "writer"]:
            d = diff(
                values(arm=ARMS[:3], **{side: [m]}),
                values(arm=ARMS[:3], **{side: ["qwen"]}),
            )
            contrasts[f"{side} {m}-qwen"] = ci(d)
            effects.append(d)
        contrasts[f"{m}-qwen reader minus writer"] = ci(diff(*effects))
        for arm in ARMS[1:]:

            def benefit(reader, arm=arm):
                return diff(
                    values(arm=[arm], reader=[reader]),
                    values(arm=["raw"], reader=[reader]),
                )

            contrasts[f"{arm} boost qwen minus {m}"] = ci(
                diff(benefit("qwen"), benefit(m))
            )
    return contrasts


if __name__ == "__main__":
    import csv

    stats, cells = score(NAMES)
    assert read("effects.json") == derive(cells, NAMES)
    with (OUT / "matrix.csv").open() as f:
        rows = list(csv.DictReader(f))
    assert len(cells) == len(rows) == 100
    names = ["Qwen 9B", "Gemma 26B", "Luna", "Qwen 35B", "Astra 6.3"]
    views = ["Report order", "Event order", "Known by date", "State on date"]
    for c, row in zip(cells, rows, strict=True):
        assert row["classifier"] == names[NAMES.index(c["writer"])]
        assert row["reader"] == names[NAMES.index(c["reader"])]
        assert row["evidence"] == views[ARMS.index(c["arm"])]
        assert c["correct"] == int(row["correct"])
        assert c["faithful"] == int(row["agrees_with_stored_state"])
        assert stats[c["writer"]]["direct"] == int(row["direct_correct"])
    for model, counts in stats.items():
        print(model, counts["report"], "/80 reports,", counts["direct"], "/60 direct")
    print("100 cells and paired contrasts matched")
