"""Development controls. Query pairs are scored only after parsing source text."""

import csv
from pathlib import Path

NOTES = Path(__file__).resolve().parents[2] / "notes/ai-generated/temporal-agreement"


def fixtures():
    for a, b in (
        ("Mara's bicycle", "Lena's car"),
        ("Mara's bicycle", "Lena's bicycle"),
        ("Mara's bicycle", "Mara's car"),
    ):
        for x, y in (("blue", "green"), ("green", "blue")):
            for text in (
                f"{a} is {x} and {b} is {y}.",
                f"{a} is {x}. {b} is {y}.",
                f"{a} is {x}, while {b} is {y}.",
                f"{a} is {x} and {b} {y}.",
            ):
                yield text, [(a, x), (b, y)]
    for text, k in [
        ("Mara's bicycle is not blue.", "negative"),
        ("Mara's bicycle might be blue.", "modal"),
        ("Is Mara's bicycle blue?", "question"),
        ("Mara's bicycle is here. Lena's car is blue.", "unrelated"),
    ]:
        yield text, [("Mara's bicycle", k)]


def reports():
    with (NOTES / "reports.csv").open() as f:
        return list(csv.DictReader(f))
