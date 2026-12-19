"""Post hoc scan of shared user-turn references across different BEAM abilities."""

import sys
from pathlib import Path

from measure import group_sources, save
from reader import load
from resolve_audit import labels


def check(b, out):
    results = []
    private = []
    for name, q, turns, targets in labels(b):
        if not targets:
            continue
        scope = name.rsplit("-", 1)[0]
        for j, c in enumerate(
            load(b / "data" / scope / "rubrics.json")["contradiction_resolution"], 1
        ):
            groups = group_sources(c, turns)
            if len(groups) != 2 or not all(
                g and all(len(o) == 1 for o in g) for g in groups
            ):
                continue
            for event, target in zip("AB", targets, strict=True):
                for side, group in enumerate(groups):
                    shared = target.intersection(int(o[0][1:]) for o in group)
                    if not shared:
                        continue
                    results.append(
                        {
                            "temporal": name,
                            "endpoint": event,
                            "contradiction": j,
                            "statement": side + 1,
                            "shared_turns": " ".join(map(str, sorted(shared))),
                        }
                    )
                    private.append(
                        [
                            name,
                            event,
                            c["topic_questioned"],
                            q["time_points"],
                            c["ideal_answer"],
                        ]
                    )
    save(out / "overlap.csv", results)
    (out.parent / "overlap-review.txt").write_text("\n".join(map(str, private)))


if __name__ == "__main__":
    check(*map(Path, sys.argv[1:]))
