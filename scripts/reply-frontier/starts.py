"""Only the frozen pre-continuation visibility sets enter the native walk."""

import json
import sys
from pathlib import Path

import numpy as np


def run(x, t, z, db):
    dest = z / "starts"
    dest.mkdir()
    for p in (x / "depth").glob("*.npz"):
        with np.load(p) as d:
            ids = d["ids"]
            rows = [ids[row <= 4].tolist() for row in d["reports"]]
        (dest / (p.stem + ".json")).write_text(json.dumps(rows))
    files = {}
    for row in json.loads((t / "one/incidents.json").read_text()):
        if row["arm"] == "ordinary":
            name = "fiction-" + row["stage"] + "-" + row["source"] + ".json"
            files.setdefault(name, {})[row["cap"]] = sorted(
                {row["source"], *row["links"], *row["relays"]}
            )
    for name, rows in files.items():
        (dest / name).write_text(json.dumps([rows[c] for c in (512, 1024)]))
    assert len(list(dest.glob("*.json"))) == 154
    # Build-only adapter. Neither the source checkout nor installed DB changes.
    adapter = Path(__file__).with_name("adapter.go.txt").resolve()
    (z / "overlay.json").write_text(
        json.dumps(
            {"Replace": {str(db / "pkg/search/replay_frontier.go"): str(adapter)}}
        )
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
