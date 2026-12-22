"""Invented minimal pairs. No benchmark text or expected outputs."""

import json
import sys
from pathlib import Path

ACTIONS = [
    ("repaired", "bike"),
    ("packed", "crate"),
    ("painted", "fence"),
    ("mailed", "letter"),
]
CONDITIONS = {
    "neither": [],
    "person": ["p"],
    "item": ["i"],
    "both": ["p", "i"],
    "person_conflict": ["p", "i", "p2"],
    "item_conflict": ["p", "i", "i2"],
    "qualified": ["p", "neg", "plan"],
    "late": ["p", "late"],
    "partial": ["p", "i"],
}


def run(out):
    units = {}

    def key(text):
        return units.setdefault(text, len(units))

    cases = []
    for v, n in ACTIONS:
        focus = key(f"She {v} it.")
        messages = {
            "p": f"Mara {v} it.",
            "i": f"She {v} the {n}.",
            "p2": f"Jo {v} it.",
            "i2": f"She {v} the table.",
            "neg": f"She did not {v[:-2] if v != 'mailed' else 'mail'} the {n}.",
            "plan": f"She may {v[:-2]} the table.",
            "late": f"She {v} the {n}.",
            "other": f"Jo {v} the table.",
        }
        for name, selected in CONDITIONS.items():
            rows = [
                {
                    "key": k,
                    "event": "B" if k == "other" else "A",
                    "time": 20 if k == "late" else j,
                    "unit": key(messages[k]),
                }
                for j, k in enumerate([*selected, "other"])
            ]
            cases.append(
                {
                    "name": name,
                    "focus": focus,
                    "rows": rows,
                    "complete": name != "partial",
                    "event": "A",
                    "time": 10,
                }
            )
    for item in (
        "Mara arrived.",
        "... by the garage.",
        "Mara repaired it.",
        "She repaired it.",
    ):
        key(item)
    (out / "units.json").write_text(json.dumps(list(units)))
    (out / "cases.json").write_text(json.dumps(cases))


if __name__ == "__main__":
    run(Path(sys.argv[1]))
