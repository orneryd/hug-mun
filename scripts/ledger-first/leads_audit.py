"""Offline meter reconciliation and paired evaluation. No model requests."""

import json
import sqlite3
import sys
from collections import Counter
from contextlib import closing
from decimal import Decimal
from pathlib import Path

import numpy as np

from clauses import csv_rows
from clock_dates import STAMP
from joint_refs import PROMPT, request
from leads_luna import LIMIT, MAIN, body, identity, jobs, readers
from measure import save, sha
from observation_audit import verify_scores
from reader import load
from resolve_audit import labels
from temporal_evaluate import compare


def meter(lab, notes):
    index = load(lab / "index.json")
    selected = load(lab / "selected.json")
    tasks = jobs(index)
    inputs = readers(lab)
    answers = {identity(p): key for key, p in inputs.items()}
    assert not answers.keys() & tasks.keys()
    total = Decimal(0)
    types = Counter()
    status = Counter()
    responses = {}
    with closing(
        sqlite3.connect((lab / "meter.sqlite").as_uri() + "?mode=ro", uri=True)
    ) as db:
        records = db.execute(
            "SELECT name,hash,status,response,info,cost FROM calls"
        ).fetchall()
    for key, h, state, text, info, cost in records:
        total += Decimal(str(cost))
        assert key == h and (key in tasks or key in answers)
        status[state] += 1
        if state != "ok":
            continue
        meta = json.loads(info)
        assert meta["model"] == "gpt-6-luna" and key not in responses
        responses[key] = text.strip()
        usage = meta["usage"]
        prefix = "reader" if key in answers else "resolver"
        types[prefix + "_input"] += usage["input_tokens"]
        types[prefix + "_output"] += usage["output_tokens"]
        types["cached"] += usage["input_tokens_details"].get("cached_tokens", 0)
        types["write"] += usage["input_tokens_details"].get("cache_write_tokens", 0)
        if key in answers:
            r = load(lab / "answers" / (answers[key] + ".json"))
            assert r["id"] == key and r["text"] == text.strip()
    assert responses.keys() == tasks.keys() | answers.keys() and 0 < total <= LIMIT
    invalid = set()

    def offline(data, alphabet):
        key = identity(body(PROMPT, data, 32))
        text = responses[key]
        if text not in set(alphabet):
            invalid.add(key)
            text = "U"
        return {"key": key, "role": text}

    for arm, rows in index.items():
        for name, row in rows.items():
            vote = request(row["refs"], row["options"], offline)
            assert row | vote == selected[arm][name]
    summary = {
        "model": "gpt-6-luna",
        "meter_cap_usd": LIMIT / 1e6,
        "meter_usd": str(total / Decimal(1_000_000)),
        "tokens": types,
        "calls": status,
        "invalid": len(invalid),
        "resolver": len(tasks),
        "reader": len(answers),
    }
    print(summary)
    (notes / "usage.json").write_text(json.dumps(summary, indent=2) + "\n")


def pairs(lab, prior, base, notes):
    selected = load(lab / "selected.json")
    control = load(prior / "selected.json")
    diag = load(prior / "diagnostic.json")
    trace = {(x["name"], x["arm"]): x for x in csv_rows(lab / "decisions.csv")}
    out = []
    for name, q, turns, groups in labels(base):
        if not groups:
            continue
        x, y = groups
        r = {"name": name, "within": int(len(x | y) == 1)}

        def hit(a, b, x=x, y=y):
            return int(a in x and b in y)

        for arm, src in [("qwen", control), *selected.items()]:
            row = src[name]
            opts = row["options"]
            if arm == "strict":
                assert opts == control[name]["options"] and bool(row["key"]) == bool(
                    control[name]["key"]
                )
            if arm == "broad":
                assert [[p["a"]["turn"], p["b"]["turn"]] for p in opts] == diag[name][
                    "split"
                ]
            pos = row["vote"] if row["key"] else int(bool(opts))
            a, b = (opts[pos - 1][k]["turn"] for k in "ab") if pos else (0, 0)
            if arm != "qwen":
                t = trace[name, arm]
                assert [a, b] == [int(t["first"]), int(t["second"])]
            r[arm + "_asked"] = int(bool(row["key"]))
            r[arm + "_attempt"] = int(bool(pos))
            r[arm + "_hit"] = hit(a, b)
            r[arm + "_available"] = int(
                any(hit(p["a"]["turn"], p["b"]["turn"]) for p in opts)
            )
            if arm == "broad":
                # Post hoc evidence audit. Presence of a date does not assign its role.
                r["both_clean"] = int(t["both_clean"])
                r["stamped_spans"] = 0
                if pos:
                    for key in ("a", "b"):
                        item = opts[pos - 1][key]
                        span = turns[item["turn"] - 1]["content"][
                            item["lo"] : item["hi"]
                        ]
                        r["stamped_spans"] += int(bool(STAMP.search(span)))
                r["first_attempt"] = int(bool(opts))
                r["first_hit"] = int(
                    bool(opts) and hit(opts[0]["a"]["turn"], opts[0]["b"]["turn"])
                )
                assert (a, b) == (
                    int(trace[name, "calendar"]["first"]),
                    int(trace[name, "calendar"]["second"]),
                )
        out.append(r)
    assert len(out) == 195 and sum(r["first_hit"] for r in out) == 58
    save(notes / "matches.csv", out)
    for k in list(out[0])[1:]:
        print(k, sum(r[k] for r in out), sum(r[k] for r in out if r["within"]))
    print(
        "strict abstentions vs qwen",
        Counter(
            (r["qwen_attempt"], r["qwen_hit"])
            for r in out
            if r["strict_asked"] and not r["strict_attempt"]
        ),
    )
    scopes = sorted({r["name"].rsplit("-", 1)[0] for r in out})
    draw = np.random.default_rng(20261217).integers(
        len(scopes), size=(10000, len(scopes))
    )

    def totals(key):
        buckets = Counter()
        for r in out:
            buckets[r["name"].rsplit("-", 1)[0]] += r[key] if key else 1
        return np.array([buckets[k] for k in scopes])[draw].sum(axis=1)

    rows = []
    for a, b in [
        ("strict", "qwen"),
        ("broad", "strict"),
        ("broad", "qwen"),
        ("broad", "first"),
    ]:
        for denom in ["all", "attempt"]:
            u, v = (
                totals(k + "_hit")
                / totals(k + "_attempt" if denom == "attempt" else "")
                for k in (a, b)
            )
            lo, hi = np.quantile(u - v, [0.025, 0.975]) * 100
            diff = [r[a + "_hit"] - r[b + "_hit"] for r in out]
            rows.append(
                {
                    "arm": a,
                    "base": b,
                    "denominator": denom,
                    "gains": diff.count(1),
                    "losses": diff.count(-1),
                    "low_pp": round(lo, 2),
                    "high_pp": round(hi, 2),
                }
            )
    save(notes / "paired.csv", rows)


def grades(lab, prior, base, overlay, notes):
    meter(lab, notes)
    # Answers are served from a new model-specific cache. Identical input hashes
    # in the Qwen folder must not be counted as cached Luna answers.
    verify_scores(lab, lab / "empty", base, overlay, "grades.csv", None, MAIN)
    control = [
        r | {"arm": "qwen"}
        for r in csv_rows(prior / "grades.csv")
        if r["arm"] == "assisted"
    ]
    results = list(csv_rows(lab / "grades.csv"))
    packets = {r["name"]: r["packet"] for r in results if r["arm"] == "assisted"}
    assert len(control) == len(packets) == 22 and all(
        packets[r["name"]] == r["packet"] for r in control
    )
    combined = lab / "combined"
    combined.mkdir(exist_ok=True)
    save(combined / "grades.csv", control + results)
    c = list(csv_rows(lab / "coverage.csv"))
    save(
        combined / "coverage.csv",
        c + [r | {"arm": "qwen"} for r in c if r["arm"] == "assisted"],
    )
    compare(combined, ["qwen", *MAIN], "qwen")
    for file in ["grades.csv", "comparisons.csv"]:
        (notes / file).write_bytes((combined / file).read_bytes())
    (notes / "decisions.csv").write_bytes((lab / "decisions.csv").read_bytes())
    files = [
        "index.json",
        "selected.json",
        "typed.json",
        "lean.json",
        "cypher.json",
        "coverage.csv",
        "decisions.csv",
        "combined/grades.csv",
        "combined/comparisons.csv",
        *(arm + "/packets.json" for arm in MAIN),
    ]
    save(notes / "hashes.csv", [{"file": k, "sha256": sha(lab / k)} for k in files])


if __name__ == "__main__":
    {"pairs": pairs, "grades": grades, "meter": meter}[sys.argv[1]](
        *map(Path, sys.argv[2:])
    )
