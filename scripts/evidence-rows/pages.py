"""Exploratory continuation over a frozen snapshot. No reference-aware stopping."""

import json
import sys
from pathlib import Path

from hints import hint
from select_rows import Bank


def pages(out):
    plans = json.loads((out / "plans.json").read_text())
    with (
        (out / "native.jsonl").open() as f,
        (out / "choices.jsonl").open() as b,
        (out / "pages.jsonl").open("x") as dest,
    ):
        for x, y in zip(f, b, strict=True):
            g = json.loads(x)
            first = json.loads(y)
            assert first["scope"] == g["scope"]
            bank = Bank(g["fields"])
            rows = []
            for plan, hit, old in zip(
                plans.pop(g["scope"]), g["answers"], first["choices"], strict=True
            ):
                parts = []
                if plan["operation"] == "interval":
                    for req, control in zip(plan["requests"], old, strict=True):
                        picks = bank.query(
                            req, "date", hit["base"], hit["guided"], limit=None
                        )["all"]["picks"]
                        assert (
                            picks[:5] == control["all"]["picks"]
                            and len(picks) == control["all"]["total"]
                        )
                        parts.append(
                            [picks[j : j + 5] for j in range(0, len(picks), 5)]
                        )
                rows.append(parts)
            print(
                json.dumps(
                    {
                        "scope": g["scope"],
                        "pages": rows,
                        "hints": [hint(r) for r in g["fields"]],
                    }
                ),
                file=dest,
            )
    assert not plans


if __name__ == "__main__":
    pages(Path(sys.argv[1]))
