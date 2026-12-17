"""Score the matched, local mock only after retrieval has finished."""

import json
import sys
from pathlib import Path

from chain_read import render
from chain_results import by_arm, contrast
from clauses import LIMIT, NOTES, csv_rows
from measure import save
from provisional_read import inputs
from reader import digest, load


def summarize(table):
    return {
        "arms": {a: by_arm(table, a) for a in ("alias", "split")},
        "changed": sum(
            v["alias"]["reader_id"] != v["split"]["reader_id"] for v in table.values()
        ),
        "split_vs_alias": contrast(table, "split", "alias"),
    }


def run(work, previous, alias, out):
    controls = {r["name"]: r for r in csv_rows(NOTES / "ledger-clauses" / "mock.csv")}
    table = {}
    rows = []
    for case in load(work / "blind.json"):
        name = case["name"]
        stem, arm = name.rsplit("-", 1)
        scope = stem.rsplit("-", 1)[0]
        old = controls[stem + "-hybrid"]
        literal, prior, latest, _ = inputs(scope, previous, alias, work)
        assert render(latest | prior | literal, case["positions"]) == case["evidence"]
        reader, judge = [load(work / r / (name + ".json")) for r in ("reader", "judge")]
        n = reader["usage"]["prompt_tokens"]
        assert n == case["measured"] <= case["budget"] == int(old["input_tokens"])
        assert len(case["evidence"]) <= LIMIT
        assert (
            sum(case["sizes"]) == len(set(case["positions"])) == len(case["positions"])
        )
        row = {
            "name": name,
            "category": old["category"],
            "arm": arm,
            "chars": len(case["evidence"]),
            "direct": case["sizes"][0],
            "mentions": case["sizes"][1],
            "evidence_sha": digest(case["evidence"]),
            "reader_id": reader["id"],
            "answer_sha": digest(reader["text"]),
            "cap": case["budget"],
            "input_tokens": n,
            "output_tokens": reader["usage"]["completion_tokens"],
            "reader_stop": reader["finish"],
            "judge_id": judge["id"],
            "judge_stop": judge["finish"],
            "credit": judge["credit"],
        }
        rows.append(row)
        pair = table.setdefault(stem, {})
        assert arm not in pair
        pair[arm] = row
    assert len(rows) == 64 and len(table) == 32
    for pair in table.values():
        x, y = pair["alias"], pair["split"]
        assert x["direct"] == y["direct"]
        if x["evidence_sha"] == y["evidence_sha"]:
            assert all(
                x[k] == y[k] for k in ("reader_id", "answer_sha", "judge_id", "credit")
            )
    stats = {"all": summarize(table)}
    for cat in ("event_ordering", "knowledge_update"):
        sub = {k: v for k, v in table.items() if v["alias"]["category"] == cat}
        assert len(sub) == 16
        stats[cat] = summarize(sub)
    save(out / "mock.csv", rows)
    (out / "mock.json").write_text(json.dumps(stats, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
