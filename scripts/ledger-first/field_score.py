"""Post-freeze retrieval and answer sensitivity analysis."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from clauses import csv_rows
from frame_score import interval
from measure import save, sha
from reader import digest, load
from resolve_audit import labels


def score(b, old, prev, lab, n):
    for item in csv_rows(n / "manifest.csv"):
        assert sha(lab / item["file"]) == item["sha256"]
    rows = load(lab / "predictions.json")
    packets = load(prev / "split/packets.json")
    credit = old / "base/notes/temporal-compounds/credit.csv"
    archive = Path(__file__).resolve().parents[2] / "notes/ai-generated"
    assert sha(credit) == sha(archive / "temporal-compounds/revised/credit.csv")
    answers = {r["name"]: r for r in csv_rows(credit) if r["arm"] == "replace"}
    gold = {name: g for name, _, _, g in labels(b)}
    assert len(rows) == len(answers) == len({x["name"] for x in rows}) == 200
    scores = defaultdict(Counter)
    paired = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    outcomes = []
    for row in rows:
        name = row["name"]
        scope = name.rsplit("-", 1)[0]
        assert row["reader"] == digest(packets[name])
        assert (
            row["packet"]
            == answers[name]["packet"]
            == digest(packets[name]["evidence"])
        )
        assert row["chars"] == len(packets[name]["evidence"]) <= 16000
        pairs = Counter()
        for i, side in enumerate(row["sides"]):
            target = gold[name][i] if gold[name] else None
            views = side["views"]
            first = {k: v[0] if v else 0 for k, v in views.items()}
            picks = side["picks"]
            if (
                picks["qwen_whole"][1]
                or any(p[1] for p in picks.values())
                or len(set(first.values())) > 1
            ):
                outcomes.append(
                    dict(
                        name=name,
                        side="AB"[i],
                        **{a: v for a, v in first.items() if a != "strict"},
                        **{a + "_turns": p[1] for a, p in picks.items()},
                        **{
                            a + "_hit": int(v in target) if target else ""
                            for a, v in first.items()
                            if a != "strict"
                        },
                    )
                )
            for arm, v in views.items():
                if arm == "strict":
                    continue
                assert sorted(v) == sorted(views["hybrid"])
                c = scores[arm]
                c["moved"] += int(first[arm] != first["hybrid"])
                if not target:
                    continue
                hit = int(first[arm] in target)
                c["mapped"] += 1
                c["first"] += hit
                pairs[arm] += hit
                c["top24"] += int(bool(set(v) & target))
                if arm in picks:
                    p = picks[arm][0]
                    c["unique_mapped"] += int(bool(p))
                    c["correct_unique"] += int(p in target)
                diff = hit - int(first["details"] in target)
                c["wins"] += int(diff > 0)
                c["losses"] += int(diff < 0)
                paired[arm][scope][0] += diff
                paired[arm][scope][1] += 1
        if gold[name]:
            for arm, c in scores.items():
                c["mapped_pairs"] += 1
                c["both_first"] += int(pairs[arm] == 2)
    summary = []
    for arm, c in scores.items():
        assert (c["mapped"], c["mapped_pairs"], c["top24"]) == (390, 195, 301)
        lo, hi = interval(paired[arm])
        summary.append(
            dict(arm=arm, **c, delta_low_pp=lo, delta_high_pp=hi)
            | {
                "unique_mapped": c.get("unique_mapped", ""),
                "correct_unique": c.get("correct_unique", ""),
            }
        )
    save(n / "scores.csv", summary)
    save(n / "decisions.csv", outcomes)
    save(
        n / "answer-replay.csv",
        [
            {
                "view": view,
                "unchanged": len(rows),
                "max_chars": max(x["chars"] for x in rows),
                "credit": sum(float(x[view]) for x in answers.values()),
                "direct": sum(int(x["direct"]) for x in answers.values()),
            }
            for view in ("original", "corrected")
        ],
    )


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
