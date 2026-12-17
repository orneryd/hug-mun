"""Offline BEAM score audit from per-question numeric records."""

import csv
import json
import math
import random
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean

SIZES = {"100K": 20, "500K": 35, "1M": 35, "10M": 10}
CATS = [
    "abstention",
    "contradiction_resolution",
    "event_ordering",
    "information_extraction",
    "instruction_following",
    "knowledge_update",
    "multi_session_reasoning",
    "preference_following",
    "summarization",
    "temporal_reasoning",
]


def load(path):
    with path.open() as f:
        rows = list(csv.DictReader(f))
    expected = {
        (s, i, k, j)
        for s, n in SIZES.items()
        for i in range(1, n + 1)
        for k in CATS
        for j in (1, 2)
    }
    assert len(rows) == len(expected) == 2000
    for r in rows:
        expected.remove(
            (r["split"], int(r["conversation"]), r["category"], int(r["question"]))
        )
        assert len(r["prompt_sha"]) == len(r["answer_sha"]) == 64
        vals = list(map(float, r["rubric_scores"].split()))
        assert vals and all(0 <= v <= 1 for v in vals)
        score = float(r["tau"]) if r["category"] == "event_ordering" else mean(vals)
        assert 0 <= score <= 1 and math.isclose(score, float(r["score"]), abs_tol=1e-12)
        assert (
            r["answer_status"] in {"ok", "incomplete"}
            and int(r["evidence_chars"]) <= 16000
        )
        assert len(r["ranks"].split()) <= 24
        r["score"] = score
    assert not expected
    return rows


def stats(rows):
    rng = random.Random(20261217)
    grouped = defaultdict(lambda: defaultdict(list))
    for r in rows:
        grouped[r["split"]][r["conversation"]].append(r["score"])
    buckets = [[mean(v) for v in table.values()] for table in grouped.values()]
    n = sum(map(len, buckets))
    vals = sorted(
        sum(sum(rng.choices(b, k=len(b))) for b in buckets) * 100 / n
        for _ in range(10000)
    )
    return {
        "questions": len(rows),
        "full_credit": sum(math.isclose(r["score"], 1) for r in rows),
        "capped": sum(r["answer_status"] == "incomplete" for r in rows),
        "percent": round(100 * mean(r["score"] for r in rows), 4),
        "low": round(vals[249], 2),
        "high": round(vals[9749], 2),
    }


def summarize(rows):
    out = {}
    for name in [*SIZES, "combined"]:
        batch = rows if name == "combined" else [r for r in rows if r["split"] == name]
        out[name] = stats(batch)
        out[name]["categories"] = {
            k: round(100 * mean(r["score"] for r in batch if r["category"] == k), 4)
            for k in CATS
        }
        events = [r for r in batch if r["category"] == "event_ordering"]
        out[name]["events"] = {
            k: round(100 * mean(float(r[k]) for r in events), 4)
            for k in ("event_precision", "event_recall", "event_f1")
        }
        out[name]["events"]["no_matches"] = sum(
            float(r["event_recall"]) == 0 for r in events
        )
        # Exploratory audit only. BEAM reports tau, not this second grader output.
        rubric = [mean(map(float, r["rubric_scores"].split())) for r in events]
        out[name]["events"]["auxiliary_rubric_percent"] = round(100 * mean(rubric), 4)
        out[name]["events"]["full_rubric_zero_matches"] = [
            [r["split"], int(r["conversation"]), int(r["question"])]
            for r, grade in zip(events, rubric, strict=True)
            if grade == 1 and float(r["event_recall"]) == 0
        ]
        out[name]["maximum_gain_fixing_capped_pp"] = round(
            100
            * sum(1 - r["score"] for r in batch if r["answer_status"] == "incomplete")
            / len(batch),
            4,
        )
    return out


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    print(json.dumps(summarize(load(Path(sys.argv[1]))), indent=2))
