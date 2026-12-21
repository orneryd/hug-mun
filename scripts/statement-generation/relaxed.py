"""Exploratory sensitivity. Credit ordered values and citations without names or line breaks."""

from score import state, ref, expected
import sys, json
from pathlib import Path
from collections import Counter

counts = Counter()
for r in map(json.loads, Path(sys.argv[1]).read_text().splitlines()):
    if r["live"]:
        continue
    a = r["arm"]
    pairs = [expected(r["id"], i, 0) for i in r["order"]]
    values = state.findall(r["text"].lower())
    sources = [k.upper() for k in ref.findall(r["text"])]
    counts[a, "exact"] += list(zip(values, sources)) == pairs and len(values) == len(
        sources
    )
    counts[a, "lines"] += sum(
        state.findall(line.lower()) == [v]
        and [s.upper() for s in ref.findall(line)] == [k]
        for line, (v, k) in zip([l for l in r["text"].splitlines() if l.strip()], pairs)
    )
print(counts)
