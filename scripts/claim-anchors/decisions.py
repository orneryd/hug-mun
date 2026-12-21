"""Compile all eligible histories into field decisions before any query."""

import json
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

from possible import NOTES, freeze


def clock(t):
    d = datetime.fromisoformat(
        json.loads((NOTES / "temporal-agreement/map.json").read_text())["reference"]
    )
    return (d + timedelta(minutes=t)).astimezone(UTC).isoformat()


def decision(xs):
    return {
        "alternatives": sorted(xs),
        "status": "conflict" if not xs else "unique" if len(xs) == 1 else "open",
    }


def compile_at(s, out):
    items, rounds = freeze(s)
    changes = {}
    checks = []
    for stage, cut, claims, _ in rounds:
        for i, (ids, minutes, required, eligible) in claims.items():
            key = items[i]["id"]
            # Agreement on group presence does not require a common witness target.
            payload = json.dumps(
                {
                    "actor": decision(ids),
                    "minute": decision(minutes),
                    "place": items[i]["place"],
                    "required": sorted(required),
                    "possible": sorted(eligible),
                },
                sort_keys=True,
            )
            versions = changes.setdefault(key, [])
            if not versions or versions[-1]["payload"] != payload:
                if versions:
                    versions[-1]["hi"] = clock(cut)
                versions.append(
                    {
                        "lo": clock(cut),
                        "hi": clock(rounds[-1][1] + 1),
                        "payload": payload,
                    }
                )
            checks.append({"key": key, "at": clock(cut), "payload": payload})
    (out / "snapshots.json").write_text(
        json.dumps({"versions": changes, "checks": checks})
    )


if __name__ == "__main__":
    compile_at(*map(Path, sys.argv[1:]))
