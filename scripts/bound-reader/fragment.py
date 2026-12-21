"""Candidate positions for identifiers. Never reconcile two reports."""

import csv
import json
import re
import sys
from pathlib import Path

from measure import save

HINT = re.compile(
    r"\b(first|start(?:s|ed|ing)?|beginning|second|third|fourth|final|last|end(?:s|ed|ing)?)\b",
    re.IGNORECASE,
)


def place(text, a, b, width):
    value = text[a:b]
    if not 0 < len(value) <= width:
        return []
    if len(value) == width:
        return [0]
    left = re.split(r"[.!?;\n]|\band\b", text[:a], flags=re.IGNORECASE)[-1]
    right = re.split(r"[.!?;\n]|\band\b", text[b:], flags=re.IGNORECASE)[0]
    positions = set()
    for m in HINT.finditer(left + " " + right):
        word = m[0].lower()
        idx = (
            width - len(value)
            if word.startswith(("end", "last", "final"))
            else {"second": 1, "third": 2, "fourth": 3}.get(word, 0)
        )
        if idx + len(value) <= width:
            positions.add(idx)
    return sorted(positions)


def read(text, items, known, width):
    cells = [set() for _ in range(width)]
    evidence = []
    for _, lo, hi, unit, _, _, _, _, _, _, raw in items:
        if unit != "identifier":
            continue
        assert raw == text[lo:hi]
        ref = raw in known
        placements = [] if ref else place(text, lo, hi, width)
        if len(placements) == 1:
            for j, c in enumerate(raw.upper(), placements[0]):
                cells[j].add(c)
        evidence.append(
            {"raw": raw, "span": [lo, hi], "reference": ref, "placements": placements}
        )
    pattern = "".join(
        next(iter(options)) if len(options) == 1 else "?" for options in cells
    )
    return {
        "pattern": pattern,
        "conflict": any(len(s) > 1 for s in cells),
        "evidence": evidence,
        "decision": None,
    }


def run(s, notes, out):
    items = json.loads((s / "field-observations-v1/parsed/fiction.json").read_text())
    with (notes / "temporal-agreement/reports.csv").open() as f:
        raw = list(csv.DictReader(f))
    predictions = []
    for i, r in enumerate(raw, 1):
        for stage, now in [
            ("receipt", int(r["received"])),
            ("final", max(int(x["received"]) for x in raw)),
            ("later", 31),
        ]:
            seen = {
                x["id"] for x in raw if int(x["received"]) <= now and x["id"] != r["id"]
            }
            prediction = read(
                r["text"], [x for x in items if x[0] == "u" + str(i)], seen, 5
            )
            predictions.append(dict(id=r["id"], stage=stage, **prediction))
    (out / "fragments.json").write_text(json.dumps(predictions))
    with (notes / "temporal-agreement/routes-key.csv").open() as f:
        keys = {r["id"]: r for r in csv.DictReader(f)}
    rows = []
    for p in predictions:
        k = p["id"]
        target = keys[k]["pattern"]
        known = [(a, b) for a, b in zip(p["pattern"], target, strict=True) if b != "?"]
        rows.append(
            {
                "id": k,
                "stage": p["stage"],
                "needed": len(known),
                "matched": sum(a == b for a, b in known),
                "incorrect": sum(
                    a != "?" and a != b
                    for a, b in zip(p["pattern"], target, strict=True)
                ),
                "full": int(p["pattern"] == target),
                "open": int("?" in p["pattern"]),
                "conflict": int(p["conflict"]),
                "report_refs": sum(x["reference"] for x in p["evidence"]),
            }
        )
    save(out / "fragments.csv", rows)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
