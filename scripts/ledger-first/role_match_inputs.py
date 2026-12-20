"""Extract the visible text only. Rebuild the immutable draft and packet locks."""

import json
import sys
from pathlib import Path

from clauses import csv_rows
from identity_slots_dates import verify
from measure import sha
from reader import load
from selective_open import STUDY as PREV
from selective_open_graph import unpack_packet
from timeline_axes import STUDY as AXES

STUDY = "temporal-role-match"


def bundles(s, notes, base, axes, packets):
    verify(notes, packets, "seal.csv", PREV)
    verify(notes, packets, "selection-seal.csv", PREV)
    assert sha(axes / "cases.json") == next(
        r["sha256"]
        for r in csv_rows(notes / AXES / "seal.csv")
        if r["file"] == "cases.json"
    )
    cases = load(axes / "cases.json")
    graphs = {
        r["scope"]: r["sha"]
        for r in csv_rows(notes / "temporal-event-spans/graphs.csv")
    }
    for file in sorted((packets / "packets").glob("*.json")):
        scope = file.stem
        if scope == "fiction":
            continue
        graph = base / "graph" / file.name
        assert sha(graph) == graphs[scope]
        bank = {"u" + k: v for k, v in load(graph)[1].items()}
        qs = load(s / "beam-m3-2026-12-17/data" / scope / "blind.json")
        group = {}
        for key, packet in load(file).items():
            name, _ = key.rsplit("_", 1)
            q = qs[int(name.rsplit("-", 1)[1]) - 1]["question"]
            cost, material = unpack_packet(bank, packet, "uncertain")
            assert cost <= 16000
            group[key] = (q, cases.get(name, {}).get("lines", []), material)
        assert len(group) == 40
        yield scope, group


def prepare(s, notes, base, axes, packets, out):
    out.mkdir(exist_ok=True)
    texts = set()
    for _, g in bundles(s, notes, base, axes, packets):
        for q, lines, material in g.values():
            texts.add(q)
            texts.update(lines)
            texts.update(x[2] for rows in material.values() for x in rows)
    for r in csv_rows(notes / STUDY / "contrasts.csv"):
        texts.update(r[k] for k in ("query", "first", "second"))
    texts.update(r["text"] for r in csv_rows(notes / "temporal-agreement/reports.csv"))
    (out / "texts.json").write_text(json.dumps(sorted(texts), separators=(",", ":")))
    print(len(texts), "distinct strings")


if __name__ == "__main__":
    prepare(*map(Path, sys.argv[1:]))
