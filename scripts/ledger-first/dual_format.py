"""Post hoc, synthetic only. This process never reads BEAM sources."""

import os
import sys
from pathlib import Path

import httpx
from clauses import csv_rows
from dual_infer import infer
from measure import save
from reader import load


def run(work, out):
    auth = Path(os.environ["LEDGER_READER_KEY_FILE"]).read_text().strip()
    port = int(os.environ["LEDGER_READER_PORT"])
    inputs = load(work / "synthetic.json")
    rows = [
        {"index": r["index"], "expected": r["expected"], "batch": r["vote"]}
        for r in csv_rows(out / "controlled.csv")
    ]
    with httpx.Client(
        base_url=f"http://127.0.0.1:{port}",
        trust_env=False,
        headers={"Authorization": "Bearer " + auth},
        timeout=300,
    ) as cli:
        for arm in ("single", "word"):
            for i, (pair, row) in enumerate(zip(inputs, rows, strict=True)):
                row[arm] = infer(
                    cli, work / "votes", f"{arm}-{i}", [pair], words=arm == "word"
                )
            print(arm, sum(r[arm] == r["expected"] for r in rows), flush=True)
    save(out / "format.csv", rows)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
