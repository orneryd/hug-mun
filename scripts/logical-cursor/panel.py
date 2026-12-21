"""Strip keys before building the graph. Score only the returned prefixes."""

import json
import sys
from collections import Counter
from pathlib import Path

from contract import decide

out = Path(sys.argv[1])
src = Path(__file__).resolve().parents[1] / "scope-end/panel.jsonl"
cases = [json.loads(s) for s in src.read_text().splitlines()]
if sys.argv[2] == "prepare":
    (out / "panel.json").write_text(
        json.dumps(
            [
                {"req": c["req"], "archive": [{"row": r["row"]} for r in c["archive"]]}
                for c in cases
            ]
        )
    )
else:
    data = json.loads((out / "decisions.json").read_text())
    scores = {}
    for limit in range(1, 5):
        scores[limit] = counts = Counter()
        for case, result in zip(cases, data["results"], strict=True):
            rows = result["Rows"][:limit]
            complete = result["Closed"][len(rows)]
            d = decide(rows, **case["req"], complete=complete)
            counts["bodies"] += len(rows)
            if complete:
                assert [d["status"], d["basis"], d["values"]] == case["key"]
                counts["exact"] += 1
                counts[d["status"]] += 1
            else:
                assert d["status"] == "unknown" and not d["values"] and not d["basis"]
                counts["incomplete"] += 1
    assert data["caught"] == 86
    (out / "panel_scores.json").write_text(
        json.dumps({"omissions": data["caught"], "scores": scores}, indent=2) + "\n"
    )
