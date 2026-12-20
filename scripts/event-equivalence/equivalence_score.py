"""Read old pair labels only after inputs and outputs have been sealed."""

import hashlib
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from clauses import csv_rows
from finish import Cache
from identity_slots_dates import verify
from judge import Judge, load, tasks
from line_evidence_audit import words
from measure import save
from timeline_axes import keywords

RULES = ("lexical", "forward", "reverse", "both", "guard")


def historic(s, notes):
    root = s / "beam-full-2026-12-17"
    cache = Cache(root)
    old = {
        f"{r['split']}-{int(r['conversation']):02}-{int(r['question'])}": r
        for r in csv_rows(notes / "beam-full/scores.csv")
        if r["category"] == "event_ordering"
    }
    env = load(root / "upstream")
    fn = env["llm_equivalence"]
    labels = {}
    traces = []

    def watch(first_paragraph, second_paragraph, llm):
        yes = fn(first_paragraph, second_paragraph, llm)
        traces.append((first_paragraph, second_paragraph, int(yes)))
        return yes

    env["llm_equivalence"] = watch
    counts = {}
    for path in sorted((root / "data").glob("*/answers.json")):
        for loc, i, cat, q, answer in tasks(path.parent):
            if cat != "event_ordering":
                continue
            r = old.pop(f"{loc.name}-{i % 2 + 1}")
            assert hashlib.sha256(answer.encode()).hexdigest() == r["answer_sha"]
            traces.clear()
            judge = Judge(cache, f"{loc.name}-{i:02}")
            lines = answer.split("\n")
            obj = env["event_ordering_score"](q["rubric"], lines, "llm", judge)
            assert math.isclose(
                obj["recall"], float(r["event_recall"])
            ) and math.isclose(obj["tau_norm"], float(r["tau"]))
            used = set()
            cursor = 0
            name = f"{loc.name}-{i + 1}"
            counts[name] = (len(lines), len(q["rubric"]))
            for row, line in enumerate(lines):
                for col, ref in enumerate(q["rubric"]):
                    if col in used:
                        continue
                    a, b, yes = traces[cursor]
                    cursor += 1
                    assert (a, b) == (ref, line)
                    w = words(ref)
                    labels[name, row, col] = (
                        yes,
                        int(len(w & keywords(line)) >= max(2, (len(w) + 1) // 2)),
                    )
                    if yes:
                        used.add(col)
                        break
            assert cursor == judge.calls
    cache.conn.close()
    assert not old and len(labels) == 11128 and len(counts) == 200
    return labels, counts


def f1(data):
    tp, fp, fn = data[..., 0], data[..., 1], data[..., 2]
    return 2 * tp / np.maximum(1, 2 * tp + fp + fn)


def results(by, methods):
    scopes = sorted(by)
    cells = np.array([[by[k][m] for m in methods] for k in scopes])
    total = cells.sum(axis=0)
    rng = np.random.default_rng(20261220)
    sample = np.zeros((10000, len(methods), 4))
    for prefix in ("100K", "500K", "1M", "10M"):
        subset = cells[[k.startswith(prefix + "-") for k in scopes]]
        draw = rng.integers(len(subset), size=(10000, len(subset)))
        sample += subset[draw].sum(axis=1)
    rows = []
    for i, m in enumerate(methods):
        tp, fp, fn, tn = map(int, total[i])
        diff = f1(sample[:, i]) - f1(sample[:, 0])
        low, high = np.quantile(diff, [0.025, 0.975])
        rows.append(
            {
                "rule": m,
                "tp": tp,
                "fp": fp,
                "fn": fn,
                "tn": tn,
                "precision": tp / max(tp + fp, 1),
                "recall": tp / max(tp + fn, 1),
                "f1": float(f1(total[i])),
                "delta": float(f1(total[i]) - f1(total[0])),
                "low": low,
                "high": high,
            }
        )
    return rows


def evaluate(s, notes, out):
    folder = out / "history"
    verify(notes, folder, "seal.csv", "event-equivalence/history")
    labels, counts = historic(s, notes)
    by = defaultdict(lambda: {m: [0, 0, 0, 0] for m in RULES})
    detail = defaultdict(Counter)
    matches = []
    for row in csv_rows(folder / "predictions.csv"):
        name, i, j = row["name"], int(row["i"]), int(row["j"])
        if (name, i, j) not in labels:
            continue
        yes, word = labels.pop((name, i, j))
        scope = name.rsplit("-", 1)[0]
        if yes:
            matches.append({"name": name, "i": i, "j": j})
        detail[name].update(
            pairs=1,
            positive=yes,
            usable=int(row["valid"]),
            shared=int(int(row["shared"]) == 1),
            veto=int(bool(row["veto"])),
            blocked=int(row["both"] != row["guard"]),
            blocked_positive=yes * int(row["both"] != row["guard"]),
        )
        for m in RULES:
            test = word if m == "lexical" else int(row[m])
            by[scope][m][(1 - yes) * 1 + (1 - test) * 2] += 1
            detail[name][m + "_yes"] += test
            detail[name][m + "_tp"] += test * yes
    assert not labels and len(by) == 100
    metrics = results(by, RULES)
    assert [metrics[0][k] for k in ("tp", "fp", "fn", "tn")] == [146, 343, 52, 10587]
    save(out / "agreement.csv", metrics)
    save(
        out / "by-question.csv",
        [
            {"name": k, "lines": counts[k][0], "targets": counts[k][1], **r}
            for k, r in detail.items()
        ],
    )
    save(out / "matched.csv", matches)
    print(
        {
            k: sum(r[k] for r in detail.values())
            for k in (
                "pairs",
                "usable",
                "shared",
                "veto",
                "blocked",
                "blocked_positive",
            )
        }
    )


if __name__ == "__main__":
    evaluate(*map(Path, sys.argv[1:]))
