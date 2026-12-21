import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

from segments import encode


def run(s, notes, out):
    previous = s / "clause-paths-v1"
    dates = s / "question-clauses-v1/replay"
    dest = out / "units"
    dest.mkdir()
    syntax = defaultdict(dict)
    with (out / "syntax.jsonl").open() as f:
        for k, src, pairs in map(json.loads, f):
            if pairs:
                syntax[k][src] = pairs
    files = sorted((previous / "graph/input").glob("*.json"))
    assert len(files) == 100
    for file in files:
        k = file.stem
        spans = json.loads((previous / "graph/spans" / file.name).read_text())["spans"]
        typed = json.loads((dates / "typed" / file.name).read_text())
        frames = json.loads((dates / "frames" / file.name).read_text())
        eligible = json.loads((previous / "native/calendar" / file.name).read_text())[
            "claims"
        ]
        by = defaultdict(list)
        for row in eligible:
            n = row["seq"]
            src, kind, day, role, mode, precision, phrase, x, y = typed[n]
            assert (
                src == row["source"]
                and day == row["day"]
                and kind == "date"
                and role in ("occurred", "completed")
                and mode == "statement"
                and precision == "day"
            )
            by[src].append((phrase, x, y, frames[str(n)]["predicate"], role, day))
        reports = json.loads(file.read_text())["reports"]
        docs = {r["id"]: r["text"] for r in reports}
        data = {
            src: encode(text, spans[src], syntax[k].get(src, []), by[src])
            for src, text in docs.items()
        }
        (dest / file.name).write_text(json.dumps(data, separators=(",", ":")))
    with (notes / "temporal-agreement/reports.csv").open() as f:
        reports = [{"id": r["id"], "text": r["text"]} for r in csv.DictReader(f)]
    spans = json.loads((previous / "replay/fiction.json").read_text())
    data = {
        r["id"]: encode(
            r["text"], spans[r["id"]], syntax["fiction"].get(r["id"], []), []
        )
        for r in reports
    }
    (dest / "fiction.json").write_text(json.dumps(data))
    (out / "fiction-input.json").write_text(
        json.dumps({"scope": "fiction", "reports": reports})
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
