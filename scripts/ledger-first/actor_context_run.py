"""Rebuild temporal projections and generate blind predictions for both corpora."""

import json
import sys
from pathlib import Path

from actor_context import METHODS, STUDY, choose, transfer
from clauses import csv_rows
from client import DB
from identity_slots_dates import verify
from measure import save, sha
from reader import load
from role_match_graph import lookup, projection, read_cache
from role_match_inputs import STUDY as PREV
from role_match_inputs import bundles
from role_match_reports import reports


def control_texts(notes, out):
    texts = sorted(
        {
            r[k]
            for r in csv_rows(notes / STUDY / "controls.csv")
            for k in ("previous", "current")
        }
    )
    (out / "texts.json").write_text(json.dumps(texts))


def run(s, notes, base, axes, packets, windows, role, out):
    for name in ["seal.csv", "extra-seal.csv"]:
        verify(notes, role, name, PREV)
    parsed = read_cache(role)
    previous = load(role / "extra.json")
    checks, scopes, stats, choices = [], [], [], {}
    for scope, views in bundles(s, notes, base, axes, packets):
        blind = load(s / "beam-m3-2026-12-17/data" / scope / "blind.json")
        with DB(base / "probe", out / "frames.log") as db:
            links, n = projection(db, views, parsed)
        scopes.append({"scope": scope, "frames": n})
        for key, (q, draft, mat) in views.items():
            item = blind[int(key.rsplit("_", 1)[0].rsplit("-", 1)[1]) - 1]
            assert q == item["question"] and len(item["ranks"]) <= 24
            ranks = {int(k[1:]): i for i, k in enumerate(item["ranks"], 1)}
            result, rows = choose(
                mat, [q, *draft], parsed, lookup(links, mat), ranks, True, checks
            )
            assert result["prior"] == previous[key]["prior"]
            result["hybrid"] = previous[key]["hybrid"]
            choices[key] = result
            stats.extend(dict(key=key, **r) for r in rows)
        print(scope, n, flush=True)
    assert len(choices) == 4000
    save(out / "signals.csv", stats)
    save(out / "frames.csv", scopes)
    (out / "choices.json").write_text(json.dumps(choices, separators=(",", ":")))

    def independent(mat, queries, parsed, frames, speakers):
        assert not any(speakers.values())
        result, _ = choose(mat, queries, parsed, frames, {}, False, checks)
        return result, []

    reports(notes, base, windows, out, parsed, [], independent, METHODS)
    old = csv_rows(role / "reports-run.csv")
    for r, b in zip(csv_rows(out / "reports-run.csv"), old, strict=True):
        assert all(
            r[k] == b[k] for k in ("report", "stage", "cut", "vehicle", "history")
        )
        assert r["prior"] == b["lexical"] and r["prior_safe"] == b["lexical_safe"]
    controls = read_cache(out)
    generated = []
    for r in csv_rows(notes / STUDY / "controls.csv"):
        a, b = r["previous"], r["current"]
        hint = transfer(
            (b, controls[b][1]),
            [(a, controls[a][1])],
            r["scope"] == "same",
            True,
            checks,
            r["channel"] == "question",
        )
        generated.append({"id": r["id"], "hint": hint})
    save(out / "transfers.csv", generated)
    with (out / "checks.jsonl").open("w") as f:
        for i in range(0, len(checks), 1000):
            print(json.dumps(checks[i : i + 1000], separators=(",", ":")), file=f)
    save(
        out / "seal.csv",
        [
            {"file": k, "sha256": sha(out / k)}
            for k in (
                "choices.json",
                "frames.csv",
                "signals.csv",
                "checks.jsonl",
                "transfers.csv",
                "reports-run.csv",
                "history.csv",
                "pair-checks.json",
                "texts.json",
                "parsed.jsonl",
            )
        ],
    )
    print(len(checks), "transfer decisions")


if __name__ == "__main__":
    args = list(map(Path, sys.argv[1:]))
    (control_texts if len(args) == 2 else run)(*args)
