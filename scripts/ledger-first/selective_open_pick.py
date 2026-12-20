"""Choose source IDs on the visible text only, before opening any grades."""

import json
import sys
from pathlib import Path

from clauses import csv_rows
from identity_slots_dates import verify
from measure import save, sha
from reader import load
from selective_open import METHODS, STUDY
from selective_open_graph import unpack_packet
from timeline_axes import STUDY as AXES
from timeline_axes import index, keywords, match
from timeline_axes_search import LIMITS


def select(material, draft):
    bank = {int(k[1:]): xs for k, xs in material.items()}
    wanted = {w for text in draft for w in keywords(text)}
    idx = index(bank, wanted)
    return [[[t, j] for t, j, _ in match(idx, text)] for text in draft]


def prepare(notes, base, axes, out):
    verify(notes, out, "seal.csv", STUDY)
    assert sha(axes / "cases.json") == next(
        r["sha256"]
        for r in csv_rows(notes / AXES / "seal.csv")
        if r["file"] == "cases.json"
    )
    cases = load(axes / "cases.json")
    picked = {}
    for file in sorted((out / "packets").glob("*.json")):
        if file.stem == "fiction":
            continue
        bank = {"u" + k: v for k, v in load(base / "graph" / file.name)[1].items()}
        for key, packet in load(file).items():
            name, _ = key.rsplit("_", 1)
            if name in cases:
                for m in METHODS:
                    _, material = unpack_packet(bank, packet, m)
                    picked[key + "_" + m] = select(material, cases[name]["lines"])
    assert len(picked) == 234 * len(METHODS) * len(LIMITS)
    path = out / "picks.json"
    path.write_text(json.dumps(picked, separators=(",", ":")))
    save(out / "selection-seal.csv", [{"file": path.name, "sha256": sha(path)}])


if __name__ == "__main__":
    prepare(*map(Path, sys.argv[1:]))
