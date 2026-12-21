"""Compare the two graph passes on identical complete responses, never rank early exits."""

import json, statistics, sys
from pathlib import Path
from report import score, here


def read(root):
    panel = [json.loads(s) for s in (here / "questions.jsonl").read_text().splitlines()]
    passed = {}
    for arm in ("paired", "easy", "hard", "kernel", "packed", "2", "8"):
        replay = json.loads((root / f"replay-{arm}.json").read_text())
        rows = json.loads((root / f"result-{arm}.json").read_text())["graph"]
        good = {}
        for r, t in zip(rows, replay, strict=True):
            assert t[:2] == [r["id"], r["live"]]
            assert t[2] >= t[3] + t[4]
            s = score.check(panel, r)
            assert not (s["stale"] or s["badretry"])
            if s["exact"] and s["verified"] == s["dated"] == s["total"]:
                good[r["id"], r["live"]] = (r, t[2:])
            else:
                assert s["abstained"]
        passed[arm] = good
    for arms in [
        ("hard", "kernel", "packed"),
        ("2", "8"),
        ("hard", "kernel", "2", "8"),
    ]:
        keys = set.intersection(*(set(passed[a]) for a in arms))
        for live in (False, True):
            keep = sorted(k for k in keys if k[1] == live)
            for k in keep:
                assert len({passed[a][k][0]["text"] for a in arms}) == 1
                assert len({passed[a][k][0]["steps"] for a in arms}) == 1
            print("live", live, "matched", len(keep))
            for arm in arms:
                obs = [passed[arm][k] for k in keep]
                steps = sum(r["steps"] for r, t in obs)
                print(
                    arm,
                    "initial ms",
                    round(statistics.median(r["ns"] for r, _ in obs) / 1e6, 2),
                    "replay ms (total, db, MLX)",
                    *[
                        round(statistics.median(xs) / 1e6, 2)
                        for xs in zip(*(t for r, t in obs))
                    ],
                    "replay steps/s",
                    round(steps * 1e9 / sum(t[0] for r, t in obs)),
                )


if __name__ == "__main__":
    read(Path(sys.argv[1]))
