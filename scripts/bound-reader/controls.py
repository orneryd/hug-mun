"""Role-switch probes. Correct ranking and factual promotion are separate checks."""

import json
import sys
from pathlib import Path

from measure import save
from measured_spans import tokenize

from bound_search import display, rank
from relation import bind, plan


def run(out):
    tokens = {(k, i): t for k, i, t in json.loads((out / "controls.json").read_text())}
    results = []
    for name, text, q, expected in json.loads(Path("fixtures.json").read_text()):
        values = [
            ["u1", lo, hi, u, v, cues, False, [], 0, len(text), text[lo:hi]]
            for lo, hi, u, v, cues in tokenize(text)
        ]
        frames = [bind(x, tokens[name, 0], text) for x in values]
        question = plan(q, tokens[name, 1])
        page = {
            "rows": [
                {
                    "user": "u1",
                    "challenges": [],
                    "observations": [{"observation": j} for j in range(len(values))],
                }
            ]
        }
        result = rank(question, page, values, frames)
        packet = display(result, values, frames, {"u1": text})
        assert packet["decision"] is None and len(packet["rows"]) == len(values)
        rows = packet["rows"]
        hit = {
            k: int(bool(v) and values[v[0]][10] == expected) if expected else ""
            for k, v in result["ranking"].items()
        }
        results.append(
            dict(
                case=name,
                target=expected or "",
                first=values[result["ranking"]["bound"][0]][10] if values else "",
                **hit,
                flags=" ".join(rows[0]["flags"]) if rows else "",
                temporal=" ".join(rows[0]["temporal"]) if rows else "",
                candidates=len(rows),
                decisions=0,
            )
        )
    save(out / "controls.csv", results)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
