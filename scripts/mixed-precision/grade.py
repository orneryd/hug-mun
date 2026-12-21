"""Apply the frozen statement scorer, paired by question, and measure copying separately."""

import json, sys, statistics
from pathlib import Path

here = Path(__file__).resolve().parent
prev = here.parent / "statement-generation"
sys.path.insert(0, str(prev))
from score import check


def med(vals):
    return round(statistics.median(vals) / 1e6, 2)


def grade(path):
    panel = list(map(json.loads, (prev / "panel.jsonl").read_text().splitlines()))
    seen = {}
    for arm in ("base", "mixed", "2", "8"):
        data = json.loads((path / (arm + ".json")).read_text())
        assert data["arm"] == arm

        def report(key, items):
            good = {i for i, x in enumerate(items) if x}
            print(
                arm,
                key,
                len(good),
                len(items),
                "misses",
                sorted(set(range(len(items))) - good),
            )
            if arm == "base":
                seen[key] = good
            elif arm == "mixed":
                print(
                    "lost", sorted(seen[key] - good), "gained", sorted(good - seen[key])
                )

        report("ops", [a == b for a, b, _ in data["ops"]])
        print("selector median ms", med([r[-1] for r in data["ops"]]))
        if "copy" in data:
            report("exact", [a == b.strip() for a, b, *_ in data["copy"]])
            report("present", [a.lower() in b.lower() for a, b, *_ in data["copy"]])
            print(
                "copy median ms",
                med([r[-1] for r in data["copy"]]),
                "active / peak",
                data["active_bytes"],
                data["copy_peak"],
            )
        for flag in (False, True):
            rows = [r for r in data["graph"] if r["live"] == flag]
            assert [r["id"] for r in rows] == list(range(24))
            scores = [check(panel, r) for r in rows]
            report(
                "live" if flag else "stable",
                [
                    s["exact"] and s["verified"] == s["total"] == s["dated"]
                    for s in scores
                ],
            )
            print(
                {k: sum(s[k] for s in scores) for k in scores[0]},
                "median / p95 ms",
                med([r["ns"] for r in rows]),
                round(sorted(r["ns"] for r in rows)[22] / 1e6, 2),
            )


if __name__ == "__main__":
    grade(Path(sys.argv[1]))
