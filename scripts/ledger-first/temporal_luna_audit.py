"""Reconcile private responses with the frozen classifier. No network access."""

import json
import sqlite3
import sys
from collections import Counter
from contextlib import closing
from decimal import Decimal
from pathlib import Path

from reader import digest, load
from temporal_classify import PROMPT, ROLES
from temporal_luna import requests


def reconcile(root, lab):
    groups = requests(root, lab)
    folder = lab / "luna"
    meter = folder / "meter.sqlite"
    with closing(sqlite3.connect(meter.as_uri() + "?mode=ro", uri=True)) as db:
        rows = db.execute(
            "SELECT name, status, response, cost, info FROM calls ORDER BY id"
        ).fetchall()
    reserve = sum(Decimal(str(row[3])) for row in rows)
    assert 0 < reserve <= 2_000_000
    tokens = Counter()
    responses = {}
    for key, status, response, _, info in rows:
        if status not in ("ok", "incomplete"):
            continue
        meta = json.loads(info)
        assert meta["model"] == "gpt-6-luna" and key not in responses
        responses[key] = response.strip()
        usage = meta["usage"]
        details = usage["input_tokens_details"]
        assert details["cache_write_tokens_details"]["ttl_12h_tokens"] == 0
        tokens.update(
            {
                "input": usage["input_tokens"],
                "output": usage["output_tokens"],
                "cached": details["cached_tokens"],
                "write": details["cache_write_tokens"],
            }
        )
    assert len(responses) == 745
    invalid = 0
    changed = 0
    pairs = Counter()
    for scope, jobs in groups.items():
        records = load(lab / "rules" / (scope + ".json"))
        qwen = load(lab / "qwen" / (scope + ".json"))
        pool = [i for i, item in enumerate(records) if item["review"]]
        for i, data in zip(pool, jobs, strict=True):
            key = digest([PROMPT, "luna", json.dumps(data, ensure_ascii=False)])
            text = responses.pop(key)
            valid = text in ROLES
            invalid += int(not valid)
            role = text if valid else "D"
            assert load(folder / "cache" / (key + ".json")) == {
                "valid": valid,
                "role": role,
                "response_hash": digest(text),
            }
            assert data["current"] == records[i]["text"]
            changed += int(records[i]["role"] != role)
            pairs[qwen[i]["role"] + "-" + role] += 1
            records[i]["role"] = role
        (folder / (scope + ".json")).write_text(json.dumps(records))
    assert not responses
    fresh = tokens["input"] - tokens["cached"] - tokens["write"]
    estimate = (
        Decimal(fresh) * Decimal(".10")
        + Decimal(tokens["cached"]) * Decimal(".01")
        + Decimal(tokens["write"]) * Decimal(".125")
        + Decimal(tokens["output"]) * Decimal(".50")
    )
    assert 0 <= estimate <= reserve
    report = {
        "model": "gpt-6-luna",
        "calls": Counter(row[1] for row in rows),
        "invalid": invalid,
        "tokens": tokens,
        "estimated_usd": str(estimate / 1_000_000),
        "meter_usd": str(reserve / 1_000_000),
        "cap_usd": 2,
        "changes_from_rules": changed,
        "qwen_to_luna": pairs,
    }
    (lab / "usage.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(report)


if __name__ == "__main__":
    reconcile(Path(sys.argv[1]), Path(sys.argv[2]))
