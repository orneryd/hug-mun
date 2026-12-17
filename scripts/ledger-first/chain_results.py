"""Join only after inference and the independent audit of evidence positions."""

import json
import sys
from pathlib import Path

from clause_results import by_arm, valid
from clauses import LIMIT, NOTES, csv_rows
from measure import save
from reader import digest, load
from summary_ledger import interval

ARMS = ("seeds", "chain", "cross")


def contrast(table, arm, control):
    values = []
    for name, items in table.items():
        a, b = items[arm], items[control]
        if valid(a) and valid(b):
            values.append((name.rsplit("-", 1)[0], a["credit"] - b["credit"], 1))
    return {
        "n": len(values),
        "delta": sum(v for _, v, _ in values),
        "wins": sum(v > 0 for _, v, _ in values),
        "ties": sum(v == 0 for _, v, _ in values),
        "losses": sum(v < 0 for _, v, _ in values),
        "interval_pp": interval(values) if values else None,
    }


def summary(table):
    return {
        "arms": {a: by_arm(table, a) for a in (*ARMS, "hybrid")},
        "contrasts": {
            f"{a}_vs_{b}": contrast(table, a, b)
            for a in ARMS
            for b in ("seeds", "hybrid")
            if a != b
        },
    }


def coverage_effects(rows):
    output = {}
    for task, metric in (("event_ordering", "hit"), ("knowledge_update", "visible")):
        table = {}
        for r in rows:
            if r["status"] == "valid" and r["task"] == task and r[metric] != "":
                k = (r["key"], r["index"])
                table.setdefault(k, {})[r["arm"]] = (int(r[metric]), int(r["groups"]))
        totals = {}
        for arm in ARMS:
            pairs = []
            for (scope, _), items in table.items():
                x, n = items[arm]
                y, m = items["seeds"]
                assert n == m
                pairs.append((scope, x - y, n))
            totals[arm] = {
                "hits": sum(v[arm][0] for v in table.values()),
                "total": sum(n for _, _, n in pairs),
                "complete": sum(v[arm][0] == v[arm][1] for v in table.values()),
                "questions": len(pairs),
                "interval_vs_seeds_pp": interval(pairs),
            }
        output[task + "_" + metric] = totals
    return output


def run(work, out):
    previous = {r["name"]: r for r in csv_rows(NOTES / "ledger-clauses" / "mock.csv")}
    audit = {
        f"{r['key']}-{int(r['index']):02}-{r['arm']}": r
        for r in csv_rows(out / "reader-coverage.csv")
    }
    table = {}
    rows = []
    for folder in (work, work / "cross"):
        for case in load(folder / "blind.json"):
            name = case["name"]
            stem, arm = name.rsplit("-", 1)
            old = previous[stem + "-hybrid"]
            meta = audit.pop(name)
            assert arm in ARMS and old["category"] == meta["task"]
            assert digest(case["evidence"]) == meta["evidence_sha"]
            assert len(case["evidence"]) == int(meta["chars"]) <= LIMIT
            answers, grade = [
                load(folder / k / (name + ".json")) for k in ("reader", "judge")
            ]
            tokens = answers["usage"]["prompt_tokens"]
            assert (
                tokens == case["measured"] <= case["budget"] == int(old["input_tokens"])
            )
            sizes = case["sizes"]
            assert sum(sizes) == len(set(case["positions"])) == len(case["positions"])
            row = {
                "name": name,
                "category": old["category"],
                "arm": arm,
                "chars": len(case["evidence"]),
                "direct": sizes[0],
                "adjacent": sizes[1] if arm == "chain" else 0,
                "mentions": sizes[-1] if arm != "seeds" else 0,
                "evidence_sha": meta["evidence_sha"],
                "reader_id": answers["id"],
                "answer_sha": digest(answers["text"]),
                "cap": case["budget"],
                "input_tokens": tokens,
                "output_tokens": answers["usage"]["completion_tokens"],
                "reader_stop": answers["finish"],
                "judge_id": grade["id"],
                "judge_stop": grade["finish"],
                "credit": grade["credit"],
            }
            rows.append(row)
            pair = table.setdefault(stem, {})
            assert arm not in pair
            pair[arm] = row
            pair["hybrid"] = dict(
                old,
                credit=float(old["credit"]),
                chars=int(old["chars"]),
                input_tokens=int(old["input_tokens"]),
            )
    assert len(table) == 32 and not audit and len(rows) == 96
    for pair in table.values():
        assert len({pair[a]["direct"] for a in ARMS}) == 1
        for a in ("chain", "cross"):
            if pair[a]["evidence_sha"] == pair["seeds"]["evidence_sha"]:
                assert pair[a]["reader_id"] == pair["seeds"]["reader_id"]
    stats = {"all": summary(table)}
    for cat in ("event_ordering", "knowledge_update"):
        sub = {k: v for k, v in table.items() if v["seeds"]["category"] == cat}
        assert len(sub) == 16
        stats[cat] = summary(sub)
    stats["character_only"] = coverage_effects(csv_rows(out / "coverage.csv"))
    save(out / "mock.csv", rows)
    (out / "summary.json").write_text(json.dumps(stats, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
