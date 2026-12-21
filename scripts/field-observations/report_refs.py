"""Build receipt-bounded raw views. Matching a report ID suggests a link only."""

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

from measure import save


def reference(text, source, known):
    return text if text != source and text in known else None


def run(notes, out):
    with (notes / "temporal-agreement/reports.csv").open() as f:
        reports = list(csv.DictReader(f))
    fields = json.loads((out / "parsed/fiction.json").read_text())
    phrases = json.loads((out / "parsed/phrases.json").read_text())
    docs = defaultdict(list)
    for src, a, b, unit, val, _, qual, _, _, _, quote in fields:
        docs[int(src[1:]) - 1].append([a, b, unit, quote])
    for src, a, b, text in phrases:
        docs[int(src[1:]) - 1].append([a, b, "phrase", text])
    result = []
    views = []
    for i, r in enumerate(reports):
        for stage, minute in (
            ("receipt", int(r["received"])),
            ("final", max(int(x["received"]) for x in reports)),
            ("later", 31),
        ):
            known = {x["id"] for x in reports if int(x["received"]) <= minute}
            items = []
            for a, b, unit, quote in docs[i]:
                assert r["text"][a:b] == quote
                target = (
                    reference(quote, r["id"], known) if unit == "identifier" else None
                )
                items.append(
                    {
                        "span": [a, b],
                        "quote": quote,
                        "kind": unit,
                        "possible_reference": target,
                        "verified": False,
                    }
                )
            views.append(
                {"source": r["id"], "as_of": minute, "stage": stage, "rows": items}
            )
            result.append(
                {
                    "id": r["id"],
                    "stage": stage,
                    "phrases": sum(x["kind"] == "phrase" for x in items),
                    "clocks": sum(x["kind"] == "clock" for x in items),
                    "possible_reference": sum(
                        x["possible_reference"] is not None for x in items
                    ),
                    "other_identifiers": sum(
                        x["kind"] == "identifier" and x["possible_reference"] is None
                        for x in items
                    ),
                }
            )
    (out / "witness.json").write_text(json.dumps(views))
    save(out / "witness.csv", result)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
