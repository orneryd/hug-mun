"""Compare the full-text replay and outer sort with the saved primary reads."""

import sys
from pathlib import Path

from measure import save, sha
from reader import load


def compare(root, dest):
    report = []
    for f in sorted((root / "runs").glob("*/result.json")):
        k = f.parent.name
        folder = root / "repeat" / k
        original = load(f)
        stable = load(folder / "stable.json")
        for pair in stable:
            assert all(r in pair["96"] for r in pair["24"])
        old = load(folder / "changes.json")
        report.append(
            {
                "key": k,
                "questions": len(original),
                "rebuild96": sum(x > 0 for x in old),
                "max_lost": max(old),
                "changed24": sum(
                    x["24"] != y["24"] for x, y in zip(original, stable, strict=True)
                ),
                "changed96": sum(
                    x["96"] != y["96"] for x, y in zip(original, stable, strict=True)
                ),
                "stable_sha": sha(folder / "stable.json"),
            }
        )
    assert len(report) == 100
    save(dest / "rebuilds.csv", report)


if __name__ == "__main__":
    compare(*map(Path, sys.argv[1:]))
