"""Exploratory replay of one changed verb phrase on the same graph seeds."""

import json, sys
from pathlib import Path
import report
from study import HERE
from trial import execute

root = Path(sys.argv[1])
panel = (HERE / "questions.jsonl").read_text()
changed = panel.replace("Report the present state of", "What is the present state of")
items = [json.loads(x) for x in changed.splitlines()]
file = root / "rewrite.jsonl"
file.write_text(changed)
for arm in ("2", "8"):
    baseline = json.loads((root / f"result-{arm}.json").read_text())["graph"]
    rows = execute(root, arm, None, file)
    scores = []
    for old, new in zip(baseline, rows, strict=True):
        assert (old["id"], old["live"]) == (new["id"], new["live"])

        def good(r):
            g = report.score.check(items, r)
            return (
                g["exact"]
                and g["total"] == g["verified"] == g["dated"]
                and not (g["stale"] or g["badretry"])
            )

        scores.append(
            [old["id"], old["live"], good(old), good(new), new["data"]["result"]]
        )
    (root / f"changed-{arm}.json").write_text(json.dumps(scores) + "\n")
    print(
        arm,
        "changed clause",
        panel.count("Report the present state of"),
        "differences",
        [x for x in scores if x[2] != x[3]],
    )
