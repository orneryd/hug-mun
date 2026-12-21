"""Freeze a blind prompt and native scores for each historical endpoint."""

import json
import random
import subprocess
import sys
from pathlib import Path

from activity_fields import LABELS, fields
from activity_vectors import frames, unit
from clauses import csv_rows
from contradiction_trial import records
from dial_native import evaluate
from measure import sha
from question_audit import proposals
from reader import digest, load


def rank(proc, text, q, docs, p, historic, off):
    ids, values = [], {}
    if text.strip() and q.any() and docs:
        rows = [
            {
                "ID": str(uid),
                "Text": words,
                "Vector": unit(x.sum(axis=0)).tolist(),
                "Features": [*(q * x).sum(axis=1).tolist(), role, int(old)],
            }
            for uid, (words, x, role, old) in sorted(docs.items())
        ]
        args = {
            "Text": text,
            "Vector": unit(q.sum(axis=0)).tolist(),
            "Documents": rows,
            "Weights": p,
        }
        a = evaluate(proc, args)
        b = evaluate(proc, args | {"Weights": [*p[:-1], 0.0]})
        assert (a["Native"], a["Fusion"]) == (b["Native"], b["Fusion"])
        ids = list(map(int, a["Native"] or []))
        if ids:
            assert a["Adapted"][0] == historic["stage2"] and b["Adapted"][0] == off
            for j, k in enumerate(ids):
                values[k] = [a["Fusion"][j], b["Logits"][j], a["Logits"][j]]
    assert ids == list(map(int, historic["order"].split()))
    return values


def run(s, notes, out):
    cache = s / "activity-action-v1"
    results = notes / "temporal-attention-dials/results"
    for r in csv_rows(results / "sealed.csv"):
        if r["file"] == "adapted.json":
            assert (
                sha(s / "attention-dials-v1/final5/output/adapted.json") == r["sha256"]
            )
    p = load(s / "attention-dials-v1/final5/plugin-weights.json")
    assert (
        len(p) == 19
        and p == load(s / "attention-dials-v1/final5/output/adapted.json")["weights"]
    )
    sources, queries = frames(s, notes, cache)
    text = fields(s, notes)
    prompts = {
        n: (q, digest(words))
        for n, q, words, _ in proposals(
            s / "temporal-independent-v1/split/packets.json",
            notes / "temporal-actions/literal.csv",
        )
    }
    prior = {
        (r["name"], r["side"]): r
        for r in csv_rows(cache / "output/decisions.csv")
        if r["arm"] == "prior"
    }
    saved = {(r["name"], r["side"]): r for r in csv_rows(results / "native.csv")}
    off = {
        (r["name"], r["side"]): r["ungated"] for r in csv_rows(results / "ablation.csv")
    }
    police = {
        (r["report"], r["cut"]): r for r in csv_rows(results / "native-motion.csv")
    }
    rng = random.Random(20261221)
    data = []

    def add(key, request, docs, v, meta):
        ids = sorted(v)
        rng.shuffle(ids)
        data.append(
            {
                "key": key,
                "request": request,
                "options": [docs[i][0] for i in ids],
                "ids": ids,
                "scores": [v[i] for i in ids],
                "meta": [meta[i] for i in ids],
            }
        )

    with (
        (out / "native.log").open("w") as log,
        subprocess.Popen(
            [str(out / "native")],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=log,
            text=True,
        ) as proc,
    ):
        for r in csv_rows(notes / "temporal-agreement/reports.csv"):
            n = r["id"]
            x, _ = sources["report", n]
            docs = {
                i: (label, queries["label", label, "a"], 0, False)
                for i, label in enumerate(LABELS, 1)
            }
            assert all(
                police[n, "arrival"][k] == police[n, "final"][k]
                for k in ("order", "stage2")
            )
            v = rank(
                proc,
                text["report", n, "a"][0],
                x,
                docs,
                p,
                police[n, "arrival"],
                off[n, "arrival"],
            )
            add(
                n,
                "Which movement does this witness directly report? " + r["text"],
                docs,
                v,
                dict.fromkeys(docs),
            )
        for n, _, ctx, _, bank in records(s, notes, out / "base"):
            query, code = prompts[n]
            for side, word in zip("ab", ("first", "second"), strict=True):
                hist = saved.pop((n, side))
                assert hist["context"] == ctx
                qkey = "question", code, side
                rec = prior[n, side]
                wanted = int(rec["wanted"])
                docs, meta = {}, {}
                for j, w in bank.items():
                    x, _ = sources["source", digest(w.words)]
                    role = (
                        0
                        if not wanted or not w.src["role"] or w.src["condition"]
                        else 1
                        if wanted == w.src["role"]
                        else -1
                    )
                    docs[j] = " ".join(w.words), x, role, j == int(rec["uid"]) // 2
                    meta[j] = [w.turn, w.src["year"], *divmod(w.src["day"], 100)]
                v = rank(
                    proc,
                    " ".join(text[qkey]),
                    queries[qkey],
                    docs,
                    p,
                    hist,
                    off[n, side],
                )
                add(
                    n + side,
                    query
                    + "\nWhich TARGET refers to the "
                    + word
                    + " event asked about?",
                    docs,
                    v,
                    meta,
                )
        proc.stdin.close()
        assert proc.wait() == 0
    assert len(data) == 420 and not saved
    (out / "panel.json").write_text(json.dumps(data))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
