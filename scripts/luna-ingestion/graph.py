"""Run the four arms in independent NornicDB stores, including the known failed controls."""

import csv
import json
import re
import subprocess
import sys
from pathlib import Path


def run(probe, out):
    root = Path(__file__).resolve().parents[2] / "notes/ai-generated/luna-ingestion"
    with out.open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["method", "query", "expected", "received", "state_match", "evidence_match"])
        for method, expected_counts in [
            ("rules", (3, 2)),
            ("supported", (9, 9)),
            ("combined", (9, 6)),
            ("source_bound", (9, 9)),
        ]:
            source = root / (method + ".cypher")
            gold = [json.loads(r[3:]) for r in source.read_text().splitlines() if r.startswith("// ")]
            result = subprocess.run(
                [probe, str(source)], capture_output=True, text=True, timeout=45, check=False
            )
            text = result.stdout
            observed = [json.loads(v) for v in re.findall(r"^\d+ (\[.*\])$", text, re.MULTILINE)]
            if (
                len(gold) != 9
                or len(observed) != 9
                or "ERROR " in text
                or result.returncode != int(expected_counts[1] < 9)
            ):
                raise ValueError("Execution failed for " + method)
            correct = full = 0
            for i, (g, a) in enumerate(zip(gold, observed, strict=True), 1):
                match = len(a) == 1 and a[0][0] == g[0][0]
                correct += match
                full += g == a
                w.writerow([method, i, str(g), str(a), int(match), int(g == a)])
            print(method, correct, full)
            if (correct, full) != expected_counts:
                raise ValueError(method)


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]))
