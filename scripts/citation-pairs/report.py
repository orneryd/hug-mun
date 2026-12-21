"""Exact component scores. Count each pair once when requiring invariance."""

import statistics, sys, json, re
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "statement-generation"))
import score

score.names = ["pearl crane", "flint shuttle"]
score.label = re.compile(r"\b(?:pearl crane|flint shuttle)\b")
original = score.expected
score.expected = lambda seed, i, v: original(seed + 353, i, v)


def bindings(data, cases):
    exact = both = wrong = mixed = ties = 0
    forced = [0, 0]
    strict = [0, 0]
    tested = 0
    decode = 0
    prefill = []
    for pair, case in zip(data, cases, strict=True):
        assert len(pair) == 2
        target, other = [l.split(": ")[1] for l in case["lines"]]
        v, c = target.split(" [")
        dv, dc = other.split(" [")
        copies = []
        successes = [[], []]
        for obs in pair:
            r = obs["copy"]
            text = r["text"].strip()
            copies.append(text == target)
            wrong += text == other
            mixed += text in (v + " [" + dc, dv + " [" + c)
            tested += len(r["tokens"]) - 1
            decode += r["decode"]
            prefill.append(r["prefill"])
            assert len(obs["scores"]) == 4
            for j, x in enumerate(obs["scores"]):
                ok = x[j % 2] > x[1 - j % 2]
                ties += x[0] == x[1]
                forced[j // 2] += ok
                successes[j // 2].append(ok)
        exact += sum(copies)
        both += all(copies)
        for j in range(2):
            strict[j] += all(successes[j])
    print(
        "copy/64 both/32 other mixed",
        exact,
        both,
        wrong,
        mixed,
        "forced/128 strict/32 (source, value)",
        forced,
        strict,
        "ties/256",
        ties,
    )
    print(
        "steps/s",
        round(tested * 1e9 / decode, 2),
        "steps",
        tested,
        "first ms",
        round(statistics.median(prefill) / 1e6, 3),
    )


def report(root):
    cases = json.loads((here / "binding.json").read_text())
    panel = [
        json.loads(line) for line in (here / "questions.jsonl").read_text().splitlines()
    ]
    assert len(cases) == 32 and len(panel) == 24
    metrics = {}
    for arm in ["paired", "easy", "hard", "kernel", "packed", "2", "8"]:
        path = root / f"result-{arm}.json"
        if not path.exists():
            continue
        d = json.loads(path.read_text())
        assert arm == d["arm"] and len(d["ops"]) == 36
        print(
            arm,
            "selector",
            sum(a == b for a, b in d["ops"]),
            "memory",
            d.get("active"),
            d.get("peak"),
        )
        metrics[arm] = d
        if "cases" in d:
            bindings(d["cases"], cases)
        for live in (False, True):
            rows = [r for r in d["graph"] if r["live"] == live]
            assert [r["id"] for r in rows] == list(range(24))
            grades = [score.check(panel, r) for r in rows]
            good = [
                r
                for r, s in zip(rows, grades)
                if s["exact"] and s["total"] == s["verified"] == s["dated"]
            ]
            print(
                "live",
                live,
                "exact",
                len(good),
                "verified/72,changed,retries,stale,badretry,abstain",
                *(
                    sum(s[k] for s in grades)
                    for k in [
                        "verified",
                        "written",
                        "retries",
                        "stale",
                        "badretry",
                        "abstained",
                    ]
                ),
                "miss",
                [r["id"] for r in rows if r not in good],
            )
            for r in rows:
                assert sum(r["db_ns"]) + r["inference"] <= r["ns"]
                r["passed"] = r in good
    if len(metrics) != 7:
        return False
    for arm in ["kernel", "packed"]:
        a, b = metrics["hard"], metrics[arm]
        print(
            arm,
            "different operations",
            sum(x != y for x, y in zip(a["ops"], b["ops"])),
            "graph",
            sum(
                (x["data"], x["text"], x["selections"])
                != (y["data"], y["text"], y["selections"])
                for x, y in zip(a["graph"], b["graph"])
            ),
        )
        pairs = [(x, y) for c, d in zip(a["cases"], b["cases"]) for x, y in zip(c, d)]
        print(
            "different token sequences",
            sum(x["copy"]["tokens"] != y["copy"]["tokens"] for x, y in pairs),
            "different A/B scores",
            sum(i != j for x, y in pairs for i, j in zip(x["scores"], y["scores"])),
        )
    for live in (False, True):
        common = set.intersection(
            *[
                {r["id"] for r in d["graph"] if r["live"] == live and r["passed"]}
                for d in metrics.values()
            ]
        )
        print("matched live", live, "n", len(common))
        for arm, d in metrics.items():
            rows = [r for r in d["graph"] if r["live"] == live and r["id"] in common]
            if not rows:
                continue

            def ms(fn):
                return round(statistics.median(map(fn, rows)) / 1e6, 3)

            print(
                arm,
                "median ms, DB, external selection",
                ms(lambda r: r["ns"]),
                ms(lambda r: sum(r["db_ns"])),
                ms(lambda r: r["inference"]),
                "steps",
                sum(r["steps"] for r in rows),
                "steps/s",
                round(
                    1e9 * sum(r["steps"] for r in rows) / sum(r["ns"] for r in rows), 1
                ),
            )
    return True


if __name__ == "__main__":
    if not report(Path(sys.argv[1])):
        sys.exit("incomplete panel")
