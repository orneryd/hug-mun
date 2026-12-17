"""Summarize matched mock answers and their frozen, release-bound evidence."""

import json
import sys
from pathlib import Path
from statistics import mean

from clauses import LIMIT, NOTES, csv_rows
from measure import save
from reader import digest, load
from summary_ledger import interval


def valid(item):
    return item["judge_stop"] == "stop" and item["credit"] in (0.0, 0.5, 1.0)


def paired(table, comparator):
    changes = []
    for name, arms in table.items():
        a, b = arms["clauses"], arms[comparator]
        if valid(a) and valid(b):
            changes.append((name.rsplit("-", 1)[0], a["credit"] - b["credit"], 1))
    return {
        "n": len(changes),
        "wins": sum(d > 0 for _, d, _ in changes),
        "ties": sum(d == 0 for _, d, _ in changes),
        "losses": sum(d < 0 for _, d, _ in changes),
        "delta": sum(d for _, d, _ in changes),
        "interval_pp": interval(changes) if changes else None,
    }


def by_arm(table, arm):
    rows = [arms[arm] for arms in table.values()]
    scored = [r for r in rows if valid(r)]
    return {
        "count": len(rows),
        "valid": len(scored),
        "truncations": sum(r["reader_stop"] != "stop" for r in rows),
        "points": sum(r["credit"] for r in scored),
        "full": sum(r["credit"] == 1 for r in scored),
        "mean_input": round(mean(r["input_tokens"] for r in rows), 2),
        "mean_chars": round(mean(r["chars"] for r in rows), 2),
        "max_chars": max(r["chars"] for r in rows),
    }


def summary(pairs):
    return {
        "arms": {arm: by_arm(pairs, arm) for arm in ("hybrid", "events", "clauses")},
        "against_hybrid": paired(pairs, "hybrid"),
        "against_archived_events": paired(pairs, "events"),
    }


def analyze(rows, previous):
    table = {}
    for row in rows:
        stem, arm = row["name"].rsplit("-", 1)
        assert row["arm"] == arm and arm in {"hybrid", "clauses"}
        pair = table.setdefault(stem, {})
        assert arm not in pair
        pair[arm] = row
    assert len(table) == 32
    for name, pair in table.items():
        assert set(pair) == {"hybrid", "clauses"}
        old = previous[name + "-events"]
        pair["events"] = dict(
            old,
            credit=float(old["credit"]),
            chars=int(old["chars"]),
            input_tokens=int(old["input_tokens"]),
        )
        assert len({r["category"] for r in pair.values()}) == 1
        orig = previous[name + "-hybrid"]
        for field in ("evidence_sha", "reader_id"):
            assert pair["hybrid"][field] == orig[field]
    stats = {"all": summary(table)}
    for cat in ("knowledge_update", "event_ordering"):
        sub = {k: v for k, v in table.items() if v["hybrid"]["category"] == cat}
        assert len(sub) == 16
        stats[cat] = summary(sub)
    stats["repeat_hybrid"] = {
        f: sum(
            str(v["hybrid"][f]) == previous[k + "-hybrid"][f] for k, v in table.items()
        )
        for f in ("answer_sha", "credit")
    }
    stats["unique_conversations"] = len({name.rsplit("-", 1)[0] for name in table})
    assert stats["unique_conversations"] == 8
    return stats


def run(root, out):
    prior = {r["name"]: r for r in csv_rows(NOTES / "ledger-first" / "mock.csv")}
    support = {
        r["key"] + "-" + r["index"].zfill(2): r for r in csv_rows(out / "support.csv")
    }
    rows = []
    for item in load(root / "blind.json"):
        name = item["name"]
        stem, arm = name.rsplit("-", 1)
        a, j = [
            load(root / folder / (name + ".json")) for folder in ("reader", "judge")
        ]
        assert len(item["evidence"]) <= LIMIT
        if arm == "clauses":
            assert digest(item["evidence"]) == support[stem]["evidence_sha"]
        rows.append(
            {
                "name": name,
                "category": support[stem]["task"],
                "arm": arm,
                "chars": len(item["evidence"]),
                "rows": item.get("rows", ""),
                "quoted": len(item["selected"]) if "selected" in item else "",
                "evidence_sha": digest(item["evidence"]),
                "reader_id": a["id"],
                "answer_sha": digest(a["text"]),
                "input_tokens": a["usage"]["prompt_tokens"],
                "output_tokens": a["usage"]["completion_tokens"],
                "reader_stop": a["finish"],
                "judge_id": j["id"],
                "judge_stop": j["finish"],
                "credit": j["credit"],
            }
        )
    result = analyze(rows, prior)
    save(out / "mock.csv", rows)
    (out / "summary.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
