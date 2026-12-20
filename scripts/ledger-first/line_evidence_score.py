"""Compare blinded local event assignments. No model or network calls."""

import shutil
import sys
from collections import defaultdict
from contextlib import closing
from pathlib import Path
from statistics import mean

from clauses import csv_rows
from competing_audit import interval
from line_evidence import ARMS, STUDY
from line_evidence_judge import (
    ALPHABET,
    CONTROL,
    followup,
    questions,
    requests,
    shuffle,
)
from measure import save, sha
from reader import load
from timeline_axes_score import align, fixed


def mapping(name, n, m, code):
    if code == "invalid":
        return {}, 0
    targets = shuffle(name, n, "target")
    candidates = shuffle(name, m, "answer")
    pairs = {}
    collisions = 0
    for j, c in zip(targets, code, strict=True):
        if c == "-":
            continue
        assert c in ALPHABET[:m]
        k = candidates[ALPHABET.index(c)]
        if k in pairs:
            collisions += 1
        else:
            pairs[k] = j
    return pairs, collisions


def measure(env, n, m, pairs):
    assert len(set(pairs.values())) == len(pairs)
    answer = [pairs.get(k, k + n) for k in range(m)]
    tau = fixed(env, list(range(n)), answer, list(range(m)))
    h = len(pairs)
    return {
        "expected": n,
        "lines": m,
        "hits": h,
        "extra": m - h,
        "missing": n - h,
        "recall": h / n,
        "precision": h / m,
        "exact_set": int(n == h == m),
        "all_hits": int(n == h),
        "perfect": int(answer == list(range(n))),
        "tau": tau,
    }


def historic(s, env, groups):
    from finish import Cache
    from judge import Judge, tasks

    root = s / "beam-m3-2026-12-17/events"
    cache = Cache(root)
    with closing(cache.conn):
        for f in sorted((root / "data").glob("*/answers.json")):
            for loc, i, cat, q, answer in tasks(f.parent):
                if cat != "event_ordering":
                    continue
                name = f"{loc.name}-{i + 1}"
                assert groups[name] == q
                raw, ref, canon = align(
                    env, Judge(cache, f"{loc.name}-{i:02}"), q, answer
                )
                assert raw == load(loc / f"{i:02}.json")["evaluation"]
                yield name, {i: ref.index(x) for i, x in enumerate(canon) if x in ref}


def score(s, notes, prior, windows, axes, lab):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "beam-full"))
    from judge import load as evaluator

    env = evaluator(s / "beam-full-2026-12-17/upstream")
    groups = {}
    for name, q, _ in questions(s, lab):
        target = load(prior / "corrected" / name.rsplit("-", 1)[0] / "rubrics.json")[
            "event_ordering"
        ]
        assert any(
            x["question"] == q["question"] and x["rubric"] == q["rubric"]
            for x in target
        )
        groups[name] = q
    old = dict(historic(s, env, groups))
    assert len(old) == 200
    path = lab / "judgments.csv"
    if not path.exists():
        shutil.copyfile(notes / STUDY / "judgments.csv", path)
    outputs = csv_rows(path)
    extra = lab / "extra.csv"
    if not extra.exists():
        shutil.copyfile(notes / STUDY / "extra.csv", extra)
    outputs += csv_rows(extra)
    rows = []
    same = {}
    for req, r in zip(
        requests(s, notes, lab) + followup(s, notes, lab), outputs, strict=True
    ):
        assert all(str(req[k]) == r[k] for k in ("name", "mode", "hash", "n", "lines"))
        assert same.setdefault(r["hash"], r["code"]) == r["code"]
        name = r["name"]
        n, m = req["n"], req["lines"]
        pairs, dup = mapping(name, n, m, r["code"])
        agrees = (
            len(set(old[name].items()) & set(pairs.items()))
            if r["mode"] == "draft"
            else 0
        )
        rows.append(
            dict(
                name=name,
                mode=r["mode"],
                collisions=dup,
                invalid=int(r["code"] == "invalid"),
                old=len(old[name]) if r["mode"] == "draft" else 0,
                agree=agrees,
                **measure(env, n, m, pairs),
            )
        )
    assert len(rows) == 1200
    save(lab / "events.csv", rows)
    by = defaultdict(dict)
    for r in rows:
        by[r["mode"]][r["name"]] = r
    totals = []
    tests = []
    for m in (*ARMS, CONTROL, "subject"):
        for split in ("all", "100K", "500K", "1M", "10M"):
            sub = [
                r
                for name, r in by[m].items()
                if split == "all" or name.startswith(split + "-")
            ]
            totals.append(
                dict(
                    mode=m,
                    split=split,
                    n=len(sub),
                    **{
                        k: round(100 * mean(x[k] for x in sub), 4)
                        if k in ("recall", "precision", "tau")
                        else sum(x[k] for x in sub)
                        for k in list(rows[0])[2:]
                    },
                )
            )
        if m != "draft":
            baseline = "split" if m == "subject" else "draft"
            for col in ("recall", "precision", "tau"):
                x, y = [
                    {name: r[col] for name, r in by[a].items()} for a in (baseline, m)
                ]
                tests.append(
                    dict(
                        mode=m,
                        baseline=baseline,
                        field=col,
                        delta_pp=round(100 * mean(y[k] - v for k, v in x.items()), 4),
                        **interval(x, y),
                    )
                )
    save(lab / "summary.csv", totals)
    save(lab / "paired.csv", tests)
    for file in ("numeric.csv", "changes.csv", "motion.csv"):
        assert sha(windows / file) == sha(axes / file)
    assert sha(axes / "citations.csv") == sha(
        notes / "temporal-timeline-axes/citations.csv"
    )
    assert sha(windows / "citations.csv") == sha(
        notes / "temporal-action-windows/citations.csv"
    )
    earlier = [
        r for r in csv_rows(windows / "citations.csv") if r["method"] == "previous"
    ]
    check = [r for r in csv_rows(axes / "citations.csv") if r["method"] == "previous"]
    assert len(check) == 22 and all(r in earlier for r in check)


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
