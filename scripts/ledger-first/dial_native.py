"""Replay the release search service on the frozen per-question candidate windows."""

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from activity_fields import LABELS, fields
from activity_vectors import frames, unit
from clauses import csv_rows
from contradiction_trial import records
from dial_train import logits
from measure import save, sha
from question_audit import proposals
from reader import digest, load


def compare(proc, text, q, docs, p, *, turn_vectors=None):
    if not text.strip() or not q.any() or not docs:
        return {
            "candidates": 0,
            "native": 0,
            "stage2": 0,
            "order": "",
            "reason": "no_query" if not q.any() else "no_docs",
        }
    rows = []
    for uid, words, x, role, old in docs:
        rows.append(
            {
                "ID": str(uid),
                "Text": words,
                "Vector": (
                    turn_vectors[uid]
                    if turn_vectors is not None and uid in turn_vectors
                    else unit(x.sum(axis=0))
                ).tolist(),
                "Features": [*(q * x).sum(axis=1).tolist(), role, int(old)],
            }
        )
    args = {
        "Text": text,
        "Vector": unit(q.sum(axis=0)).tolist(),
        "Documents": rows,
        "Weights": p,
    }
    on = evaluate(proc, args)
    off = evaluate(proc, args | {"Weights": [*p[:-1], 0.0]})
    assert (on["Native"], on["Fusion"]) == (off["Native"], off["Fusion"]), (on, off)
    ids = on["Native"] or []
    return {
        "candidates": len(ids),
        "native": ids[0] if ids else 0,
        "stage2": on["Adapted"][0] if ids else 0,
        "ungated": off["Adapted"][0] if ids else 0,
        "order": " ".join(ids),
        "reason": "ranked" if ids else "empty",
    }


def evaluate(proc, args):
    rows, p = args["Documents"], args["Weights"]
    proc.stdin.write(json.dumps(args) + "\n")
    proc.stdin.flush()
    line = proc.stdout.readline()
    while line and not line.startswith('{"Native":'):
        line = proc.stdout.readline()
    if not line:
        raise RuntimeError("native run stopped, see native.log")
    result = json.loads(line)
    ids = result["Native"] or []
    if not ids:
        return result
    features = {r["ID"]: r["Features"] for r in rows}
    x = np.array(
        [[*features[j], v * 61 / 2] for j, v in zip(ids, result["Fusion"], strict=True)]
    )
    _, score, _ = logits(x, np.array(p))
    assert np.allclose(score, result["Logits"], rtol=0, atol=1e-9)
    assert sorted(ids) == sorted(result["Adapted"]) and len(set(ids)) == len(ids)
    # NornicDB rerankScoresFlat retains the fused order below this spread.
    scores = dict(zip(ids, result["Logits"], strict=True))
    flat = max(scores.values()) - min(scores.values()) < 0.05
    expected = ids if flat else sorted(ids, key=scores.get, reverse=True)
    assert result["Adapted"] == expected
    return result


def run(s, notes, cache, base, lab, exe):
    out = lab / "output"
    assert sha(out / "sealed.csv") == sha(
        notes / "temporal-attention-dials/results/sealed.csv"
    )
    for r in csv_rows(out / "sealed.csv"):
        assert sha(out / r["file"]) == r["sha256"]
    assert csv_rows(out / "events.csv")[0]["matching_weights"] == "19"
    p = load(lab / "plugin-weights.json")
    assert p == load(out / "adapted.json")["weights"]
    rows, motion = replay(s, notes, cache, base, lab, exe, p)
    stripped = []
    for r in [*rows, *motion]:
        stripped.append(
            {
                "name": r.get("name", r.get("report")),
                "side": r.get("side", r.get("cut")),
                "ungated": r.pop("ungated", 0),
            }
        )
    save(out / "ablation.csv", stripped)
    save(
        out / "ablation-seal.csv",
        [{"file": "ablation.csv", "sha256": sha(out / "ablation.csv")}],
    )
    save(out / "native.csv", rows)
    save(out / "native-motion.csv", motion)
    save(
        out / "native-seal.csv",
        [
            {"file": f, "sha256": sha(out / f)}
            for f in ("events.csv", "native.csv", "native-motion.csv")
        ],
    )


def replay(s, notes, cache, base, lab, exe, p):
    sources, queries = frames(s, notes, cache)
    text = fields(s, notes)
    keys = {
        n: digest(words)
        for n, _, words, _ in proposals(
            s / "temporal-independent-v1/split/packets.json",
            notes / "temporal-actions/literal.csv",
        )
    }
    prior = {
        (r["name"], r["side"]): r
        for r in csv_rows(base / "output/decisions.csv")
        if r["arm"] == "prior"
    }
    motion = []
    rows = []
    with (
        (lab / "native.log").open("w") as log,
        subprocess.Popen(
            [str(exe)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=log,
            text=True,
        ) as proc,
    ):
        for r in csv_rows(notes / "temporal-agreement/reports.csv"):
            x, _ = sources["report", r["id"]]
            docs = [
                (i, label, queries["label", label, "a"], 0, False)
                for i, label in enumerate(LABELS, 1)
            ]
            picks = compare(proc, text["report", r["id"], "a"][0], x, docs, p)
            for cut in ("arrival", "final"):
                motion.append(dict(report=r["id"], cut=cut, **picks))
        for n, _, ctx, _, bank in records(
            s, notes, base.joinpath("base", *(["prior"] * 6))
        ):
            for k in "ab":
                qkey = ("question", keys[n], k)
                wanted = int(prior[n, k]["wanted"])
                old = int(prior[n, k]["uid"]) // 2
                docs = []
                for j, w in sorted(bank.items()):
                    x, _ = sources["source", digest(w.words)]
                    role = (
                        0
                        if not wanted or not w.src["role"] or w.src["condition"]
                        else 1
                        if wanted == w.src["role"]
                        else -1
                    )
                    docs.append((j, " ".join(w.words), x, role, j == old))
                picks = compare(proc, " ".join(text[qkey]), queries[qkey], docs, p)
                rows.append(dict(name=n, side=k, context=ctx, **picks))
            if len(rows) % 80 == 0:
                print(len(rows), flush=True)
        proc.stdin.close()
        assert proc.wait() == 0
    assert len(rows) == 400 and len(motion) == 40
    return rows, motion


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
