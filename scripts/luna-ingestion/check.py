"""Verify frozen files and regenerate the graph fixture without contacting OpenAI."""

import csv
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import request
from evaluate import HERE, compare


def verify():
    for line in (HERE / "pre.sha").read_text().splitlines():
        digest, name = line.split("  ", 1)
        if hashlib.sha256((HERE / name).read_bytes()).hexdigest() != digest:
            raise ValueError(name)
    if (
        hashlib.sha256(json.dumps(request.payload()).encode()).hexdigest()
        != (HERE / "request.sha").read_text().strip()
    ):
        raise ValueError("changed prompt or schema")
    subprocess.run([sys.executable, "-m", "unittest", "test_pilot"], cwd=Path(__file__).resolve().parent, check=True)
    with tempfile.TemporaryDirectory() as work:
        out = Path(work)
        compare(out)
        for name in [
            "comparison.csv",
            "rules.cypher",
            "supported.cypher",
            "combined.cypher",
            "source_bound.cypher",
        ]:
            if (out / name).read_bytes() != (HERE / name).read_bytes():
                raise ValueError(name)
    with (HERE / "comparison.csv").open() as f:
        scores = list(csv.DictReader(f))
    for arm, n in [("rules", 15), ("model", 23), ("supported", 23), ("combined", 23)]:
        group = [r for r in scores if r["method"] == arm]
        if len(group) != 24 or sum(int(r["exact"]) for r in group) != n:
            raise ValueError(arm)
    print("Verified frozen response replay. No API requests.")


if __name__ == "__main__":
    verify()
