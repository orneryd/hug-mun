"""Build two-address scopes before consulting any reference labels."""

import json
import sys
from pathlib import Path


def prepare(w, out):
    view = out / "view"
    view.mkdir()
    (view / "queries").mkdir()
    (out / "admitted").mkdir()
    for name in ("receipts", "ticks.json", "run.mod", "run.sum"):
        (view / name).symlink_to(w / name)
    for path in sorted((w / "queries").glob("*.json")):
        data = json.loads(path.read_text())
        pairs = data["pairs"]
        order = json.loads((w / "native" / path.name).read_text())
        loc = {k: i for i, k in enumerate(order)}
        reports = data["reports"] + data.get("replies", [])
        assert len(reports) == len(loc) and {r["id"] for r in reports} == loc.keys()
        assert len(set(map(tuple, pairs))) == len(pairs)
        rows = []
        for a, b in pairs:
            assert a != b
            role = "citation" if path.name.startswith("fiction-") else "reply"
            rows.append(
                {
                    "role": role,
                    "form": json.dumps([a, b]),
                    "ids": sorted([a, b], key=loc.get),
                }
            )
        (view / "queries" / path.name).write_text(json.dumps({"reports": reports}))
        (out / "admitted" / path.name).write_text(json.dumps(rows))
    assert len(list((out / "admitted").glob("*.json"))) == 154


if __name__ == "__main__":
    prepare(*map(Path, sys.argv[1:]))
