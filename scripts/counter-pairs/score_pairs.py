"""Keep question-level outcomes, both-order scores and per-request timing distinct."""

from pathlib import Path
import statistics, json, re, sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "statement-generation"))
import score

score.names = ["copper lift", "birch tram"]
score.label = re.compile(r"\b(?:copper lift|birch tram)\b")
original = score.expected
score.expected = lambda seed, i, v: original(seed + 101, i, v)


def med(ns):
    return round(statistics.median(ns) / 1e6, 3)


def report(root):
    panel = [json.loads(x) for x in (here / "questions.jsonl").read_text().splitlines()]
    cases = json.loads((here / "binding.json").read_text())
    assert len(panel) == 24 and len(cases) == 32
    passed = {False: {}, True: {}}
    for arm in ["unpaired", "paired", "restored", "2", "8"]:
        d = json.loads((root / f"result-{arm}.json").read_text())
        assert arm == d["arm"] and len(d["ops"]) == 36
        print(arm, "operations", sum(a == b for a, b in d["ops"]))
        if "cases" in d:
            stats = []
            for example, pair in zip(cases, d["cases"], strict=True):
                pos = example["index"]
                target = example["lines"][pos].split(": ")[1]
                other = example["lines"][1 - pos].split(": ")[1]
                good = [
                    s[pos ^ j] > s[1 - (pos ^ j)] for j, (s, _, _) in enumerate(pair)
                ]
                copied = [text.strip() == target for s, text, n in pair]
                stats.append(
                    [
                        all(good),
                        all(copied),
                        sum(good),
                        sum(copied),
                        sum(text.strip() == other for s, text, n in pair),
                    ]
                )
            print("choice/copy both, singles, wrong other", list(map(sum, zip(*stats))))
        for live in (False, True):
            rows = [r for r in d["graph"] if r["live"] == live]
            assert [r["id"] for r in rows] == list(range(24))
            outcome = [score.check(panel, r) for r in rows]
            wins = [
                i
                for i, s in enumerate(outcome)
                if s["exact"] and s["total"] == s["verified"] == s["dated"]
            ]
            good = [rows[i] for i in wins]
            passed[live][arm] = {i: rows[i] for i in wins}
            assert len(good) + sum(s["abstained"] for s in outcome) == len(rows)
            assert not any(s["stale"] or s["badretry"] for s in outcome)
            assert all(sum(r["db_ns"]) + r["inference"] <= r["ns"] for r in rows)
            print(
                "live",
                live,
                "pass",
                len(wins),
                "misses",
                sorted(set(range(24)) - set(wins)),
                {k: sum(s[k] for s in outcome) for k in outcome[0]},
            )
            print(
                "median overall / successful / DB successful / model successful",
                med([r["ns"] for r in rows]),
                med([r["ns"] for r in good]),
                med([sum(r["db_ns"]) for r in good]),
                med([r["inference"] for r in good]),
            )
            print(
                "db time share",
                [
                    round(sum(x) / sum(sum(r["db_ns"]) for r in good), 3)
                    for x in zip(*(r["db_ns"] for r in good))
                ],
            )

    for live, arms in passed.items():
        common = set.intersection(*(set(results) for results in arms.values()))
        print("common live", live, "questions", len(common))
        for arm, results in arms.items():
            rows = [results[i] for i in common]
            elapsed = sorted(r["ns"] for r in rows)
            print(
                arm,
                "median / min / max / DB / external inference ms",
                med(elapsed),
                med(elapsed[:1]),
                med(elapsed[-1:]),
                med([sum(r["db_ns"]) for r in rows]),
                med([r["inference"] for r in rows]),
                "reads",
                sum(r["reads"] for r in rows),
            )
        assert all(
            len({results[i]["text"] for results in arms.values()}) == 1 for i in common
        )


if __name__ == "__main__":
    report(Path(sys.argv[1]))
