"""Expose all retained alternatives and an explicit follow-up, never a guessed winner."""

import json
import sys
from collections import Counter
from pathlib import Path

from measure import save

from hints import hint


def render(req, group, fields):
    out = []
    for pos in group["picks"]:
        source, kind, val, role, issue, precision, quote, start, stop = fields[pos]
        needs = ["bind_event"]
        if issue != "reported":
            needs.append(issue)
        if precision == "missing_year":
            needs.append("supply_year")
        if kind == "date":
            if not req["roles"]:
                needs.append("clarify_date_role")
            elif role not in req["roles"]:
                needs.append("check_date_role")
        out.append(
            {
                "source": source,
                "recorded_turn": int(source[1:]),
                "field": kind,
                "value": val,
                "role": role,
                "precision": precision,
                "issue": issue,
                "quote": quote,
                "span": [start, stop],
                "needs": needs,
                "provisional": hint(fields[pos]),
            }
        )
    return {
        "value": None,
        "status": "candidates" if out else "absent",
        "next": "resolve_event" if out else "find_source",
        "matches": group["total"],
        "distinct_values": group["distinct"],
        "omitted": group["omitted"],
        "rows": out,
    }


def packets(out):
    plans = json.loads((out / "plans.json").read_text())
    with (
        (out / "native.jsonl").open() as a,
        (out / "choices.jsonl").open() as b,
        (out / "returned.jsonl").open("w") as dst,
    ):
        for x, y in zip(a, b, strict=True):
            g = json.loads(x)
            r = json.loads(y)
            assert r["scope"] == g["scope"]
            for plan, options in zip(plans.pop(g["scope"]), r["choices"], strict=True):
                answers = []
                for req, group in zip(plan["requests"], options, strict=True):
                    if "all" in group:
                        answer = render(req, group["all"], g["fields"])
                    elif group["status"] == "unsupported":
                        answer = {
                            "status": "unsupported",
                            "next": "clarify_operation",
                            "value": None,
                            "rows": [],
                        }
                    else:
                        answer = {
                            "status": "mentions_only",
                            "next": "bind_events",
                            "value": None,
                            "rows": sorted(group["sources"], key=lambda v: int(v[1:])),
                        }
                    answers.append(answer)
                print(
                    json.dumps({"scope": g["scope"], "plan": plan, "answers": answers}),
                    file=dst,
                )
    assert not plans


def verify_police(out, notes):
    import csv

    data = json.loads((out / "domains.json").read_text())
    with (notes / "temporal-agreement/routes-key.csv").open() as f:
        key = {r["id"]: r for r in csv.DictReader(f) if r["origin"] == r["id"]}
    seq = data["series"]
    seen = data["receipts"]
    assert len(key) == 18
    rows = []
    for stage in ("arrival", "final", "later31"):
        stats = {a: Counter() for a in ["actor", "minute", "joint", "order"]}
        for k, start in seen.items():
            cut = (
                start
                if stage == "arrival"
                else max(seen.values())
                if stage == "final"
                else 31
            )
            (p,) = [
                r["payload"]
                for r in seq[k]
                if r["since"] <= cut and (r["until"] is None or cut < r["until"])
            ]
            if "/" in k:
                t, u = [int(key[j]["truth_minute"]) for j in k.split("/")]
                target = {"order": int(t > u) - int(t < u)}
            else:
                v = key[k]["entity"]
                t = int(key[k]["truth_minute"])
                target = {"actor": v, "minute": t, "joint": [v, t]}
                stats["joint"]["invalid_cross_products"] += len(
                    p["actor"]["alternatives"]
                ) * len(p["minute"]["alternatives"]) - len(p["joint"]["alternatives"])
            for name, expected in target.items():
                result = p[name]
                opts = result["alternatives"]
                stats[name].update(
                    n=1,
                    conditional=int(result["status"] == "conditional"),
                    wrong=int(
                        result["value"] is not None and result["value"] != expected
                    ),
                    missing=int(expected not in opts),
                    open=int(result["status"] == "open"),
                    conflict=int(result["status"] == "inconsistent"),
                )
        for name, v in stats.items():
            rows.append(
                {
                    "stage": stage,
                    "field": name,
                    **v,
                    "invalid_cross_products": v.get("invalid_cross_products", ""),
                }
            )
    save(out / "police.csv", rows)


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    packets(folder)
    verify_police(folder, Path(sys.argv[2]))
