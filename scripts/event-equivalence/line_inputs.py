"""Collect only the blind generated lines, with question-vector compatibility probes."""

import json
import sys
from pathlib import Path

from identity_slots_dates import verify
from measure import save, sha
from reader import load


def run(s, notes, out):
    verify(notes, out / "ground", "inputs.csv", "event-equivalence/ground")
    pairs = load(out / "ground/text.json")
    lines = [pairs[r["ab"]][1] for r in load(out / "ground/rows.json")]
    probes = [
        load(p)[0]["question"]
        for p in sorted((s / "beam-m3-2026-12-17/data").glob("*/blind.json"))
    ]
    assert len(probes) == 100 and all(lines)
    data = list(dict.fromkeys(lines + probes))
    path = out / "lines/text.json"
    path.write_text(json.dumps([[x, x] for x in data]))
    save(out / "lines/inputs.csv", [{"file": "text.json", "sha256": sha(path)}])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
