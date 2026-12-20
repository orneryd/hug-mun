"""Explain where the same expected item can be located at an assumed citation index."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from clauses import csv_rows
from identity_slots_dates import verify
from inventory_more import MORE, NEW
from joint_assignment_citations import measure
from layout_reader import SEED, SPLITS
from measure import save
from reader import load
from role_match_score import records
from selective_open import render
from source_inventory import ARMS, STUDY
from timeline_axes import keywords


def locate(bank, groups, ref):
    if len(groups) != len(ref):
        return [""] * len(ref)
    hits = {
        k: [keywords(x[2]) for x in bank.get(k, [])]
        for group in groups
        for option in group
        for k in option
    }
    return [
        measure([g], [item], hits, True)[0] for g, item in zip(groups, ref, strict=True)
    ]


def loss(bank, options, groups, ref):
    """First expansion that restores strict support. Only score unseen items."""
    full = defaultdict(list)
    for k, j, _, _ in options:
        full[k].append(bank[k][j])
    turns = {k: bank[k] for k in full}
    return [
        "clip" if a else "statement" if b else "message"
        for a, b in zip(
            locate(full, groups, ref), locate(turns, groups, ref), strict=True
        )
    ]


def locations(s, notes, base, packets, out):
    for f in ("seal.csv", "more-lock.csv", "peak-lock.csv"):
        verify(notes, out, f, STUDY)
    rows = []
    missing = {
        (r["name"], int(r["item"]))
        for r in csv_rows(out / "audit.csv")
        if r["prior"] == "unpaired" and r["decision"] == "X"
    }
    losses = []
    prior = None
    for name, cat, n, _, _, bank, _, groups, ref in records(s, base, packets):
        if cat != "event_ordering" or n != 192:
            continue
        scope = name.rsplit("-", 1)[0]
        if scope != prior:
            prior = scope
            packets_a = load(out / "pack" / (scope + ".json"))
            packets_b = load(out / "more" / (scope + ".json"))
            peak = load(out / "peak" / (scope + ".json"))
        pools = {"graph": bank}
        for m, options in (packets_a[name] | packets_b[name] | peak[name]).items():
            _, pools[m] = render(bank, options, set())
        labels = {k: locate(v, groups, ref) for k, v in pools.items()}
        stages = {}
        for j in range(len(ref)):
            support = {k: labels[k][j] for k in ("graph", *ARMS, *MORE, *NEW)}
            assert all(v <= support["graph"] for v in support.values())
            rows.append({"name": name, "item": j + 1, **support})
            if (
                (name, j + 1) in missing
                and support["graph"] == 1
                and not support["draft"]
                and not support["chain"]
            ):
                if not stages:
                    stages = {
                        m: loss(bank, packets_a[name][m], groups, ref)
                        for m in ("draft", "chain")
                    }
                losses.append(
                    {
                        "name": name,
                        "item": j + 1,
                        **{m: v[j] for m, v in stages.items()},
                    }
                )
    assert len(losses) == 175
    save(out / "loss.csv", losses)
    assert len(rows) == 1536 and sum(r["graph"] != "" for r in rows) == 783
    save(out / "locations.csv", rows)


def differences(rows):
    """Item-weighted difference in full-support rates. Resample clusters by split."""
    counts = defaultdict(lambda: np.zeros(4, dtype=int))
    for r in rows:
        if r["prior"] == "paired":
            continue
        i = 0 if r["prior"] == "unpaired" else 2
        box = counts[r["name"].rsplit("-", 1)[0]]
        box[i] += r["decision"] in ("M", "S")
        box[i + 1] += 1
    assert len(counts) == 100
    rng = np.random.default_rng(SEED)
    samples = np.zeros((10000, 4), dtype=int)
    for split in SPLITS:
        values = np.array(
            [v for k, v in sorted(counts.items()) if k.startswith(split + "-")]
        )
        samples += values[rng.integers(0, len(values), size=(10000, len(values)))].sum(
            axis=1
        )
    assert np.all(samples[:, 1::2] > 0)
    a, b, c, d = sum(counts.values())
    lo, hi = np.quantile(
        samples[:, 0] / samples[:, 1] - samples[:, 2] / samples[:, 3], [0.025, 0.975]
    )
    return {
        "full": a,
        "unpaired": b,
        "control": c,
        "rotated": d,
        "difference": a / b - c / d,
        "lower": lo,
        "upper": hi,
    }


def join(out):
    audit = csv_rows(out / "audit.csv")
    matched = {(r["name"], r["item"]): r for r in csv_rows(out / "locations.csv")}
    result = []
    for label in ("paired", "unpaired", "rotated"):
        subset = [r for r in audit if r["prior"] == label]
        counts = Counter(r["decision"] for r in subset)
        assert not counts.keys() - set("MSPX")
        result.append(
            {"prior": label, "n": len(subset), **{k: counts[k] for k in "SMPX"}}
        )
    save(out / "labels.csv", result)
    save(out / "audit-delta.csv", [differences(audit)])
    summary = defaultdict(Counter)
    for r in audit:
        if r["prior"] == "rotated":
            continue
        flag = matched.pop((r["name"], r["item"]))
        group = summary[r["prior"], r["decision"]]
        group["n"] += 1
        if not flag["graph"]:
            group["unmapped"] += 1
            continue
        if flag["graph"] == "0":
            group["no_signal"] += 1
            continue
        group["graph"] += 1
        a, b = (flag[k] == "1" for k in ("draft", "chain"))
        key = (
            "both"
            if a and b
            else "draft_only"
            if a
            else "chain_only"
            if b
            else "neither"
        )
        group[key] += 1
        group["combined"] += int(flag["combined"])
    assert not matched
    fields = (
        "n",
        "unmapped",
        "no_signal",
        "graph",
        "draft_only",
        "chain_only",
        "both",
        "neither",
        "combined",
    )
    save(
        out / "gap.csv",
        [
            {"prior": p, "label": q, **{k: t[k] for k in fields}}
            for (p, q), t in sorted(summary.items())
        ],
    )


if __name__ == "__main__":
    {"locations": locations, "join": join}[sys.argv[1]](*map(Path, sys.argv[2:]))
