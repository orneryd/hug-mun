"""Build independent NornicDB graphs on the previous dual timeline schema."""

import sys
import time
from pathlib import Path

from dual_graph import build
from reader import load

ARMS = ("alone", "context")


def proposals(work, dual, arm, scope):
    pairs = load(dual / "pairs" / (scope + ".json"))["items"]
    path = work / "pairs" / (scope + ".json")
    if not path.exists():
        raise FileNotFoundError(path)
    candidates = load(path)
    votes = {x["id"]: x for x in candidates}
    assert len(votes) == len(pairs) == len(candidates)
    for p in pairs:
        row = votes[p["id"]]
        assert row["scope"] == scope and row["current"] == [
            p["a"]["text"],
            p["b"]["text"],
        ]
        p["vote"] = row[arm]
    return pairs


def materialize(arm, work, root, oc, dual, stream=False):
    assert arm in ARMS
    dest = work / arm
    dest.mkdir(exist_ok=True)
    probe = dest / "dualprobe"
    if not probe.exists():
        probe.symlink_to(work / "dualprobe")

    def provide(scope):
        if stream:
            deadline = time.monotonic() + 180
            path = work / "pairs" / (scope + ".json")
            while (
                not path.exists()
                and time.monotonic() < deadline
                and not (work / "infer.status").exists()
            ):
                time.sleep(1)
            time.sleep(0.1)
        return proposals(work, dual, arm, scope)

    build(dest, root, oc, None, provider=provide)


if __name__ == "__main__":
    materialize(sys.argv[1], *map(Path, sys.argv[3:]), stream=sys.argv[2] == "stream")
