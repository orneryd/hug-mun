"""Validate split-arm identity and local trial budget before scoring."""

import json
import sys
from pathlib import Path

from chain_read import render
from chain_results import by_arm, contrast
from clauses import LIMIT, NOTES, csv_rows
from frame_reader import graphs
from measure import save
from reader import digest, load


def summarize(pairs, control, variant):
    return {
        "arms": {arm: by_arm(pairs, arm) for arm in (control, variant)},
        "changed": sum(
            v[control]["reader_id"] != v[variant]["reader_id"] for v in pairs.values()
        ),
        f"{variant}_vs_{control}": contrast(pairs, variant, control),
    }


def run(work, chain, alias, prior, out):
    def lookup(scope):
        (literal, previous, latest, _), extra = graphs(
            scope, chain, alias, prior, work, ("event",)
        )
        return extra["event"] | latest | previous | literal

    score_pairs(work, out, "provisional", "split", "event", lookup)


def score_pairs(work, out, study, control, variant, lookup):
    archived = {
        r["name"]: r
        for r in csv_rows(NOTES / study / "mock.csv")
        if r["arm"] == control
    }
    rows = []
    pairs = {}
    for item in load(work / "blind.json"):
        name = item["name"]
        stem, arm = name.rsplit("-", 1)
        scope = stem.rsplit("-", 1)[0]
        old = archived[stem + "-" + control]
        assert arm in (control, variant)
        assert render(lookup(scope), item["positions"]) == item["evidence"]
        answer, grade = [
            load(work / role / (name + ".json")) for role in ("reader", "judge")
        ]
        tokens = answer["usage"]["prompt_tokens"]
        assert tokens == item["measured"] <= item["budget"] == int(old["cap"])
        assert (
            sum(item["sizes"]) == len(item["positions"]) == len(set(item["positions"]))
        )
        assert item["sizes"][0] == int(old["direct"]) and len(item["evidence"]) <= LIMIT
        row = {
            "name": name,
            "category": old["category"],
            "arm": arm,
            "chars": len(item["evidence"]),
            "direct": item["sizes"][0],
            "mentions": item["sizes"][1],
            "evidence_sha": digest(item["evidence"]),
            "reader_id": answer["id"],
            "answer_sha": digest(answer["text"]),
            "cap": item["budget"],
            "input_tokens": tokens,
            "output_tokens": answer["usage"]["completion_tokens"],
            "reader_stop": answer["finish"],
            "judge_id": grade["id"],
            "judge_stop": grade["finish"],
            "credit": grade["credit"],
        }
        if arm == control:
            assert {k: str(v) for k, v in row.items()} == old
        if row["evidence_sha"] == old["evidence_sha"]:
            assert all(
                row[k] == old[k] for k in ("reader_id", "answer_sha", "judge_id")
            )
        pairs.setdefault(stem, {})[arm] = row
        rows.append(row)
    assert len(rows) == 64 and len(pairs) == 32
    save(out / "mock.csv", rows)
    stats = {"all": summarize(pairs, control, variant)}
    for cat in ("event_ordering", "knowledge_update"):
        sample = {k: v for k, v in pairs.items() if v[control]["category"] == cat}
        assert len(sample) == 16
        stats[cat] = summarize(sample, control, variant)
    (out / "mock.json").write_text(json.dumps(stats, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
