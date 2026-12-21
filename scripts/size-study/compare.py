"""Score row identity, free text and complete verified answers independently."""

import sys, json, re, statistics
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "citation-pairs"))
from report import score, here as fixtures


def lookup(question, lines):
    matched = []
    for line in lines:
        key, value = line.split(": ", 1)
        if re.search(r"(?<!\w)" + re.escape(key) + r"(?!\w)", question, re.I):
            matched.append(value)
    return matched[0] if len(matched) == 1 else None


def metrics(cases, rows):
    picks = []
    copies = []
    ties = mixed = steps = ns = 0
    for case, pair in zip(cases, rows, strict=True):
        key, target = case["lines"][0].split(": ")
        other = case["lines"][1].split(": ")[1]
        a, b = target.split(" [")
        c, d = other.split(" [")
        assert a != c and b != d and len(pair) == 2
        choices = []
        texts = []
        for flip, obs in enumerate(pair):
            logits = obs["scores"]
            choices.append(logits[flip] > logits[1 - flip])
            ties += logits[0] == logits[1]
            gen = obs["copy"]
            text = gen["text"].strip()
            texts.append(text == target)
            mixed += text in [a + " [" + d, c + " [" + b]
            steps += len(gen["tokens"]) - 1
            ns += gen["decode"]
        picks.append(choices)
        copies.append(texts)
    return dict(
        select=sum(map(all, picks)),
        select_single=sum(map(sum, picks)),
        ties=ties,
        copy=sum(map(all, copies)),
        copy_single=sum(map(sum, copies)),
        mixed=mixed,
        steps_s=round(steps * 1e9 / ns, 1),
        steps=steps,
    )


def report(root):
    cases = json.loads((fixtures / "binding.json").read_text())
    panel = [
        json.loads(s) for s in (fixtures / "questions.jsonl").read_text().splitlines()
    ]
    assert len(cases) == 32 and len(panel) == 24
    results = {}
    for arm in ("2", "8", "mixed", "q4", "q6", "q8", "base", "vocab", "ffn"):
        path = root / f"result-{arm}.json"
        if not path.exists():
            continue
        d = json.loads(path.read_text())
        assert arm == d["arm"] and len(d["ops"]) == 36
        obs = dict(operations=sum(a == b for a, b in d["ops"]))
        if "cases" in d:
            files = json.loads((root / f"size-{arm}.json").read_text())
            obs.update(
                metrics(cases, d["cases"]),
                size=sum(x[0] for x in files.values()),
                active=d["active"],
                peak=d["peak"],
            )
        for cond, live in [("stable", False), ("live", True)]:
            graph = [x for x in d["graph"] if x["live"] == live]
            assert [x["id"] for x in graph] == list(range(24))
            grades = [score.check(panel, r) for r in graph]
            good = [
                r
                for r, g in zip(graph, grades)
                if g["exact"] and g["total"] == g["dated"] == g["verified"]
            ]
            obs[cond] = dict(
                correct=len(good),
                median_ms=round(statistics.median(r["ns"] for r in good) / 1e6, 2)
                if good
                else None,
                **{
                    k: sum(g[k] for g in grades)
                    for k in ["verified", "written", "stale", "badretry", "abstained"]
                },
            )
        results[arm] = obs
    results["exact_lookup"] = sum(
        all(
            lookup(case["copy"], lines) == case["lines"][0].split(": ")[1]
            for lines in (case["lines"], case["lines"][::-1])
        )
        for case in cases
    )
    return results


if __name__ == "__main__":
    r = report(Path(sys.argv[1]))
    print(json.dumps(r, indent=1))
    if len(r) != 10:
        sys.exit("incomplete")
