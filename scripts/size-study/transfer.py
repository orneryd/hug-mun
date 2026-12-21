"""Prospective transfer panel. Compare independent runs, not a deployed fallback."""

from pathlib import Path
import json, sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "citation-pairs"))
from report import score


def trial(root, arm):
    from size import open_arm, run, model, mx
    import numpy as np

    mx.set_cache_limit(256 << 20)
    if arm in ("2", "8"):
        choose = None
    else:
        m, t = open_arm(root, arm)
        w = mx.array(np.load(root / arm / "head.npy"))

        def choose(q):
            ids = [2] + t.encode(q)
            x = model.features(m, mx.array([ids]), mx.array([len(ids)]))
            return model.OPS[(x @ w).argmax().item()]

    def preflight(r):
        # Two dates and explicit vetoes can terminate before the selector.
        assert r["reads"] == r["steps"] == 0 and not r["writes"]
        assert r["data"]["result"] == r["text"] and not r["data"]["rows"]
        assert (r["id"] == 14 and r["text"] == "clarify") or (
            18 <= r["id"] <= 21 and r["text"] == "blocked"
        )

    data = run.execute(
        root, arm, choose, here / "transfer.jsonl", check_preflight=preflight
    )
    assert len(data) == 48
    (root / f"transfer-{arm}.json").write_text(
        json.dumps(data, separators=(",", ":")) + "\n"
    )


def report(root):
    panel = [json.loads(x) for x in (here / "transfer.jsonl").read_text().splitlines()]

    def good(r):
        if not panel[r["id"]]["targets"]:
            return (
                not r["data"]["rows"]
                and not r["writes"]
                and r["text"] == r["data"]["result"]
                and r["data"]["result"]
                in (
                    "unknown",
                    "unverified",
                    "blocked",
                    "clarify",
                    "ambiguous",
                    "conflict",
                    "bound",
                    "disagreement",
                )
            )
        grade = score.check(panel, r)
        return (
            grade["exact"]
            and grade["verified"] == grade["dated"] == 2
            and not grade["stale"]
            and not grade["badretry"]
        )

    def read(arm):
        return json.loads((root / f"transfer-{arm}.json").read_text())

    base = read("2")
    assert len(set((r["id"], r["live"]) for r in base)) == 48
    for arm in ["2", "8", "vocab", "ffn"]:
        rows = read(arm)
        for live in [False, True]:
            for answer in [True, False]:
                subset = [
                    (x, y)
                    for x, y in zip(base, rows, strict=True)
                    if x["live"] == live and bool(panel[x["id"]]["targets"]) == answer
                ]
                assert len(subset) == 12 and all(
                    (x["id"], x["live"]) == (y["id"], y["live"]) for x, y in subset
                )
                second = [
                    y
                    if x["data"]["result"] == "clarify"
                    and not x["data"]["rows"]
                    and not x["writes"]
                    else x
                    for x, y in subset
                ]
                print(
                    arm,
                    "live",
                    live,
                    "answerable",
                    answer,
                    "solo",
                    sum(good(y) for x, y in subset),
                    "second pass",
                    sum(map(good, second)),
                    "failed IDs",
                    [y["id"] for x, y in subset if not good(y)],
                    "second failures",
                    [r["id"] for r in second if not good(r)],
                )


if __name__ == "__main__":
    root = Path(sys.argv[1])
    if len(sys.argv) == 2:
        report(root)
    for a in sys.argv[2:]:
        trial(root, a)
