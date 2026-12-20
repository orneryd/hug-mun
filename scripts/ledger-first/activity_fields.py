"""Prepare a private, content-addressed field cache. No labels or answers."""

import os
import re
import sys
from pathlib import Path

import numpy as np
from clauses import csv_rows
from comparable import archive, literal
from comparable_luna import jobs
from measure import save, sha
from origin_routes import describe
from reader import digest

LABELS = ("drift", "weave", "cross the line")
PATTERNS = (r"\bdrift\w*", r"\bweav\w*", r"\b(?:crossed|went over) the line\b")


def maneuver(text):
    if not describe(text)[1] or re.search(
        r"\b(repeating|relaying|said|heard)\b", text, re.IGNORECASE
    ):
        return ""
    hits = [
        m.group() for pattern in PATTERNS if (m := re.search(pattern, text.casefold()))
    ]
    return hits[0] if len(hits) == 1 else ""


def fields(s, notes):
    codes = archive(s, notes, notes / "temporal-comparable/proposals.csv")
    result = {}
    for panel, words in jobs(s, notes):
        if panel == "fiction":
            continue
        key = panel, digest(words)
        for side in "ab" if panel == "question" else "a":
            code = codes[key].get(side, {})
            result[*key, side] = tuple(
                " ".join(literal(words, code, k)) for k in ("action", "theme", "actor")
            )
    for r in csv_rows(notes / "temporal-agreement/reports.csv"):
        vehicle = re.search(
            r"\b(?:(?:green|white|blue|dark) )?(?:car|hatchback|van|vehicle|compact)\b",
            r["text"].lower(),
        )
        result["report", r["id"], "a"] = (
            maneuver(r["text"]),
            vehicle.group() if vehicle else "",
            r["source"],
        )
    for label in LABELS:
        result["label", label, "a"] = (label, "", "")
    return result


def prepare(s, notes, lab):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "literature"))
    from embed import embed

    folder = lab / "vectors"
    folder.mkdir(exist_ok=True, mode=0o700)
    spans = sorted({t for row in fields(s, notes).values() for t in row if t})
    pending = [t for t in spans if not (folder / digest(t)).exists()]
    print(len(spans), "distinct inputs", len(pending), "missing", flush=True)
    for i in range(0, len(pending), 4):
        batch = pending[i : i + 4]
        for text, v in zip(batch, embed(batch), strict=True):
            tmp = folder / "temp"
            with tmp.open("wb") as f:
                np.save(f, np.array(v, dtype=np.float32), allow_pickle=False)
            tmp.replace(folder / digest(text))
        if i % 200 == 0:
            print(i + len(batch), flush=True)
    save(
        lab / "vectors.csv",
        [{"key": digest(t), "sha": sha(folder / digest(t))} for t in spans],
    )


if __name__ == "__main__":
    os.umask(0o077)
    prepare(*map(Path, sys.argv[1:]))
