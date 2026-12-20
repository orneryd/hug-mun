"""Record path offers in the same order as the frozen search calls."""

import json
import sys
from pathlib import Path
from unittest.mock import patch

import gaps
from bridge import retrieve
from clauses import csv_rows
from identity_slots_dates import verify
from measure import save, sha


def run(s, notes, prior, out):
    out.mkdir()
    (out / "graph").mkdir()
    (out / "graph/probe").symlink_to(prior / "graph/probe")
    for name in ("actions", "index.csv", "inventory.csv", "observations"):
        (out / name).symlink_to(prior / name)
    paths = []

    def record(execute, index, obs, pairs, q, qvec, vector):
        result = retrieve(execute, index, obs, pairs, q, qvec, vector)
        paths.append({"pairs": pairs, "joint": result["joint"], "flat": result["flat"]})
        return result

    with patch.object(gaps, "retrieve", record):
        gaps.run(s, notes, prior, out)
    verify(notes, out, "seal.csv", "chain-gaps")
    rows = csv_rows(out / "paths.csv")
    assert len(rows) == len(paths) == 2000
    named = {}
    for r, p in zip(rows, paths, strict=True):
        assert int(r["pairs"]) == len(p["pairs"])
        for mode in ("joint", "flat"):
            assert all(0 <= i < len(p["pairs"]) for i in p[mode])
        named[r["name"]] = p
    assert len(named) == 2000
    (out / "offers.json").write_text(json.dumps(named))
    save(
        out / "offers.csv",
        [{"file": "offers.json", "sha256": sha(out / "offers.json")}],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
