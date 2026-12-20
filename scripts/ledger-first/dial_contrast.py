"""Offline treatment on role-conflicting candidates. Seal predictions before scoring."""

import sys
from pathlib import Path

import numpy as np
from clauses import csv_rows
from dial_native import replay
from dial_train import gradient, histories, logits
from measure import save, sha
from reader import load


def contrasts(seed, n, near):
    x, target = histories(seed, n)
    rows = np.arange(n)
    other = (target + 1) % x.shape[1]
    x[rows, target, 3] = 1
    x[rows, other, 3] = -1
    if near:
        x[rows, other, :3] = x[rows, target, :3]
    return x, target


def fit(start, near):
    x, target = contrasts(20261222, 1024, near)
    p = np.array(start, dtype=float)
    for _ in range(100):
        p[6:] -= 0.7 * gradient(x, target, p)[6:]
    return p.tolist()


def simulate(p):
    x, target = contrasts(20261223, 512, True)
    _, score, _ = logits(x, np.asarray(p))
    return int((score.argmax(axis=1) == target).sum())


def prepare(notes, lab):
    base = lab / "base"
    window = base.joinpath("base", *(["prior"] * 7), "protected/output")
    window.mkdir(parents=True, exist_ok=True)
    for path, src in [
        (window / "retrieval.csv", notes / "temporal-requery/protected/retrieval.csv"),
        (base / "output", notes / "temporal-activity-action/results"),
    ]:
        if not path.exists():
            path.symlink_to(src.resolve())
        assert path.resolve() == src.resolve()
    return base


def run(s, notes, cache, plugin, lab):
    old = notes / "temporal-attention-dials/results"
    hashes = {r["file"]: r["sha256"] for r in csv_rows(old / "sealed.csv")}
    assert sha(plugin / "output/adapted.json") == hashes["adapted.json"]
    start = load(plugin / "plugin-weights.json")
    assert start == load(plugin / "output/adapted.json")["weights"]
    base = prepare(notes, lab)
    out = lab / "output"
    out.mkdir()
    expected = csv_rows(old / "native.csv") + csv_rows(old / "native-motion.csv")
    picks = [
        {"name": r["name"], "side": r["side"]} for r in csv_rows(old / "ablation.csv")
    ]
    stats = []
    for arm, p in [
        ("original", start),
        ("random", fit(start, False)),
        ("near", fit(start, True)),
    ]:
        run_dir = lab / arm
        run_dir.mkdir()
        beam, motion = replay(s, notes, cache, base, run_dir, lab / "native", p)
        for record, prev, row in zip(beam + motion, expected, picks, strict=True):
            for key, v in prev.items():
                if key != "stage2" or arm == "original":
                    assert str(record[key]) == v, (arm, key, v, record[key])
            assert (row["name"], row["side"]) == (
                record.get("name", record.get("report")),
                record.get("side", record.get("cut")),
            )
            row[arm] = int(record["stage2"])
            row[arm + "_off"] = int(record.get("ungated", 0))
        for suffix, w in [("", p), ("_off", [*p[:-1], 0.0])]:
            stats.append({"arm": arm + suffix, "trials": 512, "correct": simulate(w)})
    assert all(
        int(r["ungated"]) == a["original_off"]
        for r, a in zip(csv_rows(old / "ablation.csv"), picks, strict=True)
    )
    save(out / "choices.csv", picks)
    save(out / "simulation.csv", stats)
    save(
        out / "seal.csv",
        [
            {"file": f, "sha256": sha(out / f)}
            for f in ("choices.csv", "simulation.csv")
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
