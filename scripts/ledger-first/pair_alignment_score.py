"""Replay every binary choice through the pinned evaluator without a model."""

import json
import math
import shutil
import sys
from collections import Counter
from pathlib import Path
from statistics import mean

from clauses import csv_rows
from competing_audit import interval
from identity_slots_dates import verify
from line_evidence import ARMS, STUDY
from line_evidence_pairs import requests
from line_evidence_score import historic
from measure import save
from pair_alignment import HERE, Trace, data, examples, run
from reader import load

MODES = ("raw", *ARMS, "placebo")
LIMITS = (1, 2, 4, 8, 0)


def decode(n, m, bits):
    """Independent reconstruction. A NO leaves the reference available for the next line."""
    assert bits.startswith("b") and set(bits[1:]) <= set("01")
    pool = list(range(1, n + 1))
    choices = iter(bits[1:])
    picks = []
    for _ in range(m):
        choice = 0
        for k in pool:
            answer = next(choices, None)
            assert answer is not None
            if answer == "1":
                choice = k
                break
        if choice:
            pool.remove(choice)
        picks.append(choice)
    assert next(choices, None) is None
    return picks


def replay(env, group, lines, r, seen):
    bits = iter(r["bits"][1:])

    def choose(p, key):
        b = next(bits, None)
        assert b in ("0", "1") and seen.setdefault(key, b) == b
        return "YES" if b == "1" else "NO"

    judge = Trace(choose)
    result = run(env, r["mode"], group, lines, judge)
    assert {k: str(x) for k, x in judge.summary(group[0], r["mode"]).items()} == r
    return result


def summarize(rows):
    for split in ("all", "empty", "matched", "100K", "500K", "1M", "10M"):
        for mode in MODES:
            sub = [
                r
                for r in rows
                if r["mode"] == mode
                and split in ("all", r["stratum"], r["name"].split("-")[0])
            ]
            yield dict(
                split=split,
                mode=mode,
                n=len(sub),
                **{
                    k: sum(r[k] for r in sub)
                    for k in (
                        "lines",
                        "expected",
                        "hits",
                        "complete",
                        "perfect",
                        "zero",
                        "calls",
                    )
                },
                **{
                    k: round(mean(r[k] for r in sub) * 100, 4)
                    for k in ("recall", "precision", "tau")
                },
            )


def deltas(rows):
    for a, b in (
        ("raw", "draft"),
        ("draft", "context"),
        ("draft", "split"),
        ("draft", "both"),
        ("split", "both"),
        ("raw", "context"),
        ("raw", "both"),
        ("draft", "placebo"),
        ("placebo", "context"),
    ):
        for metric in ("recall", "precision", "tau"):
            x, y = (
                {r["name"]: r[metric] for r in rows if r["mode"] == mode}
                for mode in (a, b)
            )
            yield dict(
                before=a,
                after=b,
                metric=metric,
                delta_pp=round(100 * (mean(y.values()) - mean(x.values())), 4),
                **interval(x, y),
            )


def metrics(name, mode, lines, q, r, scores, old, checks):
    ref = q["rubric"]
    n, m = len(ref), len(lines)
    ids = decode(n, m, r["bits"])
    checks.append([n, [x == "1" for x in r["bits"][1:]], ids])
    matches = {(i, k - 1) for i, k in enumerate(ids) if k}
    hits = len(matches)
    # The evaluator may additionally count an unmatched line literally equal to a label.
    literal = sum(x in ref and k == 0 for x, k in zip(lines, ids, strict=True))
    assert math.isfinite(scores["tau_norm"])
    if literal == 0:
        assert scores["recall"] == hits / n and scores["precision"] == hits / m
    return {
        "name": name,
        "mode": mode,
        "stratum": "matched" if old else "empty",
        "expected": n,
        "lines": m,
        "hits": hits,
        "literal": literal,
        "complete": int(hits == n),
        "perfect": int(ids == list(range(1, n + 1))),
        "zero": int(hits == 0),
        "calls": int(r["calls"]),
        "old": len(old),
        "overlap": len(matches & set(old.items())) if mode == "raw" else "",
        "recall": scores["recall"],
        "precision": scores["precision"],
        "tau": scores["tau_norm"],
    }


def controls(samples):
    for k in LIMITS:
        n = sum(len(first) for _, _, first in samples)
        hits = sum(
            0 < p and (not k or p <= k) for _, _, first in samples for p in first
        )
        yield {
            "max_lines": k or "all",
            "targets": n,
            "any_yes": hits,
            "eligible": sum(len(first) for _, m, first in samples if m >= k),
            "rate_pct": round(100 * hits / n, 4),
            "questions": sum(
                any(0 < p and (not k or p <= k) for p in first)
                for _, _, first in samples
            ),
        }


def capacity(lab, rows, checks):
    parts = {}
    for r in csv_rows(lab / "decisions.csv"):
        spans = parts.setdefault(r["name"], [])
        assert len(spans) == int(r["slot"])
        spans.append(int(r["parts"]))
    mapped = {(r["mode"], r["name"]): x[2] for r, x in zip(rows, checks, strict=True)}
    for mode in MODES:
        counts = Counter()
        for r in rows:
            if r["mode"] != mode:
                continue
            name = r["name"]
            ids = mapped[mode, name]
            prev = mapped["draft", name]
            sizes = parts[name] if mode in ("split", "both") else [1] * len(prev)
            assert sum(sizes) == len(ids)
            counts["short"] += int(len(ids) < r["expected"])
            counts["excess"] += int(len(ids) > r["expected"])
            counts["unreachable"] += max(0, r["expected"] - len(ids))
            counts["actual_misses"] += r["expected"] - r["hits"]
            counts["added"] += len(set(ids) - set(prev) - {0})
            counts["lost"] += len(set(prev) - set(ids) - {0})
            offset = 0
            multi = 0
            for width in sizes:
                multi += int(sum(map(bool, ids[offset : offset + width])) > 1)
                offset += width
            counts["multi_parents"] += multi
            counts["multi_questions"] += int(multi > 0)
        yield {"mode": mode, **counts}


def fate(picks, slot, target, code):
    occupied = target in picks[:slot]
    first = 0 < picks[slot] < target
    if occupied and first:
        return "both"
    if occupied:
        return "event"
    if first:
        return "line"
    assert (picks[slot] == target) == (code == "YES")
    return "kept" if code == "YES" else "no"


def score(s, notes, lab, out):
    verify(notes, lab, "seal.csv", STUDY)
    env, groups = data(s)
    historical = dict(historic(s, env, {name: q for name, q, _ in groups}))
    assert len(historical) == 200 and sum(map(bool, historical.values())) == 119
    views = load(lab / "views.json")
    verify(notes, out, "hint-seal.csv", HERE)
    for name, entry in load(out / "placebo.json").items():
        views[name].update(entry)
    seen = {}
    checks = []
    rows = []
    negatives = []
    for mode in (*MODES, "other", "probes"):
        path = out / (mode + ".csv")
        if not path.exists():
            shutil.copyfile(notes / HERE / path.name, path)
        if mode == "probes":
            break
        for (group, lines), r in zip(
            examples(groups, views, mode), csv_rows(path), strict=True
        ):
            assert r["mode"] == mode
            name, q, _ = group
            result = replay(env, group, lines, r, seen)
            if mode == "other":
                negatives.append((name, len(lines), result))
            else:
                rows.append(
                    metrics(name, mode, lines, q, r, result, historical[name], checks)
                )
    counts = Counter()
    raw = {
        r["name"]: x[2] for r, x in zip(rows, checks, strict=True) if r["mode"] == "raw"
    }
    audit = []
    for p, r, previous in zip(
        requests(s, lab),
        csv_rows(out / "probes.csv"),
        csv_rows(lab / "pair-choices.csv"),
        strict=True,
    ):
        key = p["hash"]
        bit = {"YES": "1", "NO": "0"}[r["code"]]
        assert key == r["hash"] == previous["hash"] and seen.setdefault(key, bit) == bit
        if p["mode"] == "positive":
            name, slot = p["name"], int(p["slot"])
            target = historical[name][slot] + 1
            state = fate(raw[name], slot, target, r["code"])
            audit.append(
                {"name": name, "slot": slot, "decision": r["code"], "fate": state}
            )
        counts[p["mode"], r["code"]] += 1
        counts[p["mode"], "agree"] += int(r["code"] == previous["code"])
    save(
        out / "repeat.csv",
        [
            {
                "mode": k,
                "yes": counts[k, "YES"],
                "no": counts[k, "NO"],
                "repeat": counts[k, "agree"],
            }
            for k in ("positive", "negative", "other")
        ],
    )
    assert len(audit) == sum(map(len, historical.values())) == 224
    save(out / "competition.csv", audit)
    assert len(rows) == 1200 and len(negatives) == 200
    save(out / "capacity.csv", list(capacity(lab, rows, checks)))
    save(out / "scores.csv", rows)
    save(out / "summary.csv", list(summarize(rows)))
    save(out / "paired.csv", list(deltas(rows)))
    save(out / "controls.csv", list(controls(negatives)))
    (out / "greedy.jsonl").write_text(
        "".join(json.dumps([n, [bits, ids]]) + "\n" for n, bits, ids in checks)
    )
    print(len(seen), "distinct prompts")


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
