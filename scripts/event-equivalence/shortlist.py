"""Select supporting statements with no access to BEAM labels or judgments."""

import math
import re
import sys
from heapq import nlargest
from pathlib import Path

from identity_slots_dates import verify
from measure import save
from packet import bank_for, checks
from reader import load
from repeat import unpack
from timeline_axes import keywords

from pairs import write_pairs

SEQUENCE = re.compile(
    r"\b(?:order|chronolog\w*|sequence|progress(?:ion|ed)?|timeline|evolv\w*|successive)\b",
    re.IGNORECASE,
)


def select(bank, packet, lines):
    size, _, _ = unpack(bank, packet)
    assert size <= 32000
    spans = []
    seen = set()
    for k, j, a, b in packet["rows"]:
        text = bank[k][j][2]
        if a or b != len(text) or text in seen:
            continue
        seen.add(text)
        spans.append((k, j, text, keywords(text)))
    for i, line in enumerate(lines):
        want = keywords(line)
        if not want:
            continue

        def strength(span, want=want):
            terms = span[3]
            return len(terms & want) / math.sqrt(4 + len(terms))

        for rank, (k, j, text, terms) in enumerate(nlargest(4, spans, key=strength)):
            if not terms & want:
                break
            yield {"i": i, "turn": k, "span": j, "rank": rank, "a": text, "b": line}


def run(s, notes, prior, out):
    verify(notes, prior, "seal.csv", "chain-gaps")
    graphs, _ = checks(notes)
    rows = []
    logs = []
    for path in sorted((s / "beam-full-2026-12-17/data").glob("*/answers.json")):
        scope = path.parent.name
        packets = load(prior / "pack" / (scope + ".json"))
        bank = bank_for(s / "event-spans-v1", scope, graphs[scope])
        for n, (q, answer) in enumerate(
            zip(load(path.parent / "blind.json"), load(path), strict=True), 1
        ):
            name = f"{scope}-{n}"
            do = bool(SEQUENCE.search(q["question"]))
            lines = answer.split("\n")
            logs.append({"name": name, "routed": int(do), "lines": len(lines)})
            if do:
                for arm in ("prior", "direct"):
                    for entry in select(bank, packets[name][arm], lines):
                        rows.append({"name": name, "arm": arm, **entry})
    assert len(logs) == 2000
    save(out / "routing.csv", logs)
    write_pairs(out, rows)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
