"""Compare frozen transcripts and changed-snapshot continuations."""

import json
import re
import sys
from pathlib import Path


def exact(item):
    value = item["expected"]
    pattern = rf"There (?:are|is) {value['count']} {value['label']} nodes?[.]"
    return bool(item["passed"] and re.fullmatch(pattern, item.get("prose", "")))


def compare(peer, root):
    for name in ("mlx4", "qat1kd", "qat3kd"):
        filename = name + "-compressed-db.jsonl"
        original = root / "original" / filename
        assert (
            original.read_bytes() == (peer / "results" / "qat" / filename).read_bytes()
        )
        left, right = [
            list(map(json.loads, p.read_text().splitlines()))
            for p in (original, root / "changed" / filename)
        ]
        assert len(left) == 16
        for a, b in zip(left, right, strict=True):
            assert a["prefix"] == b["prefix"] and a["question"] == b["question"]
            assert a["expected"]["label"] == b["expected"]["label"]
            assert a["expected"]["count"] + 7 == b["expected"]["count"]
            assert a["passed"] == b["passed"]
        print(
            name,
            sum(r["passed"] for r in left),
            sum(map(exact, left)),
            sum(map(exact, right)),
            sum(exact(a) and exact(b) for a, b in zip(left, right)),
        )


if __name__ == "__main__":
    compare(*map(Path, sys.argv[1:]))
