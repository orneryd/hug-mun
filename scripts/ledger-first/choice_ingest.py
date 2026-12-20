"""Materialize source-addressed assertions over frozen visible turns, without questions."""

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

from clauses import csv_rows
from field_retain import mentions
from joint_refs import ASK, QUESTION, SPLIT
from measure import save, sha
from parallel_search import passage
from reader import digest, load
from requery import cost
from witness_gate import REJECT, role

BOUNDARY = re.compile(
    r"(?<=[.?!])\s+|[;\n]+|\s+(?:and|but|then|while)\s+(?=(?:then\s+)?(?:\w+ed|sold|took|got|went|paid|made|won|wrote|left|lost|gave|saw|flew|drove)\b)",
    re.IGNORECASE,
)
STOP = re.compile(
    r"\b(?:hypothetical|said|heard|relayed|relaying|repeating|incorrect|superseded|reportedly)\b",
    re.IGNORECASE,
)
CONDITIONAL = re.compile(
    r"\b(?:if|unless|might|would|could|pending|possibly|maybe|never|not)\b|n['’]t\b",
    re.IGNORECASE,
)


def split(turn, text):
    dates = list(mentions(text))
    # A sentence break or comma inside a recognized calendar expression is not a boundary.
    cuts = sorted(
        (m.start(), m.end())
        for pattern in (BOUNDARY, SPLIT, QUESTION)
        for m in pattern.finditer(text)
        if not any(a < m.end() and m.start() < b for a, b, *_ in dates)
    )
    start = 0
    for lo, hi in [*cuts, (len(text), len(text))]:
        if lo < start:
            start = max(start, hi)
            continue
        body = text[start:lo]
        a = start + len(body) - len(body.lstrip())
        b = start + len(body.rstrip())
        start = hi
        if b <= a:
            continue
        part = text[a:b]
        stamps = [[y, m, d, u, v] for u, v, m, d, y in dates if a <= u < v <= b]
        prior = re.split(r"[.!?;\n]", text[:a])[-1]
        blocked = bool(
            REJECT.search(part)
            or STOP.search(part)
            or ASK.match(part)
            or CONDITIONAL.search(prior)
            or STOP.search(prior)
        )
        yield {
            "turn": turn,
            "start": a,
            "end": b,
            "text": part,
            "dates": stamps,
            "role": role(part),
            "blocked": blocked,
        }


def rows(notes):
    base = notes / "temporal-attention-window/results"
    for r in csv_rows(base / "seal.csv"):
        if r["file"] in {"inventory.csv", "windows.csv"}:
            assert sha(base / r["file"]) == r["sha256"]
    return [r for r in csv_rows(base / "windows.csv") if r["arm"] == "base"]


def ingest(s, notes, lab):
    groups = defaultdict(list)
    for r in rows(notes):
        groups[r["name"].rsplit("-", 1)[0]].append(r)
    inv = {
        r["scope"]: r["inputs"]
        for r in csv_rows(notes / "temporal-attention-window/results/inventory.csv")
    }
    assert set(groups) == set(inv) and len(groups) == 100
    ledger = {}
    stats = []
    for scope, windows in groups.items():
        path = s / "ledger-first-2026-12-17/inputs" / (scope + ".json")
        assert sha(path) == inv[scope]
        raw = dict(load(path))
        store = {}
        for r in windows:
            turns = list(map(int, r["turns"].split()))
            texts = [passage(raw[t]) for t in turns]
            assert len(set(turns)) == len(turns) <= 24 and digest(texts) == r["context"]
            assert (
                sum(cost(t, x) for t, x in zip(turns, texts, strict=True))
                == int(r["chars"])
                <= 16000
            )
            for t, text in zip(turns, texts, strict=True):
                if t in store:
                    continue
                parts = list(split(t, text))
                assert all(text[x["start"] : x["end"]] == x["text"] for x in parts)
                assert sum(len(x["dates"]) for x in parts) == len(list(mentions(text)))
                store[t] = parts
        ledger[scope] = store
        items = [a for values in store.values() for a in values]
        stats.append(
            {
                "scope": scope,
                "turns": len(store),
                "assertions": len(items),
                "dated": sum(bool(x["dates"]) for x in items),
                "multiple": sum(len(x["dates"]) > 1 for x in items),
                "digest": digest(items),
            }
        )
    ledger["fiction"] = {
        r["id"]: list(split(r["id"], r["text"]))
        for r in csv_rows(notes / "temporal-agreement/reports.csv")
    }
    (lab / "ledger.json").write_text(json.dumps(ledger, ensure_ascii=False))
    save(lab / "inventory.csv", stats)


if __name__ == "__main__":
    ingest(*map(Path, sys.argv[1:]))
