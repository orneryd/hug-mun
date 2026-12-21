"""Evaluate explicit and impossible source questions after all predictions are locked."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from clauses import csv_rows
from identity_slots_dates import verify
from measure import save
from reader import load

from lineage import parse
from local_source import digest, prompt

METHODS = (
    "word",
    "flat",
    "guided",
    "check",
    "flatChecked",
    "guarded",
    "model",
    "modelChecked",
    "jointReview",
)


def predict(r, method):
    if method == "modelChecked":
        return r["check"] if r["model"] == r["check"] else None
    if method == "jointReview":
        return r["guarded"] if r["model"] == r["guarded"] else None
    return r[method]


def run(notes, out):
    for file in ("inputs-seal", "reader-seal"):
        verify(notes, out, file + ".csv", "source-traces")
    cases = load(out / "cases.json")
    inputs = load(out / "inputs.json")
    truth = {
        r["id"]: r["origin"]
        for r in csv_rows(notes / "temporal-agreement/routes-key.csv")
    }
    masked = load(out / "masked.json")
    scores = defaultdict(Counter)
    totals = defaultdict(Counter)
    details = []
    matched = {}
    for line in (out / "inference/decisions.jsonl").read_text().splitlines():
        r = json.loads(line)
        uid = r["uid"]
        scope, kind, target = cases.pop(uid)
        options, text = inputs.pop(uid)
        assert digest(prompt(options, text)) == r["stamp"]
        subset = "fixture" if kind == "fiction" else "constructed"
        a = totals[subset]
        a.update(
            n=1,
            links=r["paths"],
            nonempty=int(bool(r["paths"])),
            guided=int(bool(r["guided"])),
            invalid=int(r["letter"] != "U" and not r["model"]),
            unanswered=int(r["letter"] == "U"),
        )
        if kind == "fiction":
            cut = next(t for k, t, _ in masked if k == scope)
            earlier = [k for k, t, _ in masked if t < cut]
            assert len(earlier) == len(options)
            if truth[scope] != scope:
                target = chr(65 + earlier.index(truth[scope]))
                kind = "relay"
            else:
                kind = "other"
            details.append(
                {
                    "id": scope,
                    "role": r["role"],
                    **{
                        m: earlier[ord(k) - 65] if (k := predict(r, m)) else ""
                        for m in METHODS
                    },
                }
            )
        if kind in ("unmarkedCopy", "sameWords"):
            matched[scope, kind] = r
        for m in METHODS:
            k = predict(r, m)
            for category in (kind, "all"):
                row = scores[subset, category, m]
                row["n"] += 1
                row["required"] += int(target is not None)
                if target and k == target:
                    row["right"] += 1
                elif k:
                    row["wrong"] += 1
                elif target:
                    row["missed"] += 1
                else:
                    row["clear"] += 1
                if kind == "mixed" and k and not r["own"]:
                    row["unsafe"] += 1
    assert not cases and not inputs and len(matched) == 200
    for scope, kind in matched:
        assert (
            matched[scope, "sameWords"]["stamp"]
            == matched[scope, "unmarkedCopy"]["stamp"]
        )
    save(
        out / "controls.csv",
        [
            {
                "subset": s,
                "case": c,
                "method": m,
                **{
                    v: r[v]
                    for v in (
                        "n",
                        "required",
                        "right",
                        "wrong",
                        "missed",
                        "clear",
                        "unsafe",
                    )
                },
            }
            for (s, c, m), r in sorted(scores.items())
        ],
    )
    save(out / "traffic.csv", [{"subset": s, **r} for s, r in sorted(totals.items())])
    save(out / "origins.csv", sorted(details, key=lambda r: r["id"]))
    strict = {k for k, _, t in masked if parse(t).role not in ("relay", "summary")}
    actual = {k for k, v in truth.items() if k == v}
    if strict != actual:
        raise ValueError("Cannot reuse the earlier source set")
    assert len(strict) == 18


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
