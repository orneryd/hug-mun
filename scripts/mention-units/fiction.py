"""Check every visible fragment against offsets returned by the new graph."""

import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from fragment import read
from measure import save
from reports import mask

from mention_view import report_view


def run(s, notes, graph, out):
    with (notes / "temporal-agreement/reports.csv").open() as f:
        reports = list(csv.DictReader(f))
    rows = json.loads((graph / "projected/fiction.json").read_text())["rows"]
    values = json.loads((s / "field-observations-v1/parsed/fiction.json").read_text())
    predictions = []
    for i, r in enumerate(reports, 1):
        src = r["id"]
        text = r["text"]
        data = report_view(src, text, rows[src], [])
        assert data["decision"] is None
        items = [x for x in values if x[0] == "u" + str(i) and x[3] == "identifier"]
        for mode in ("whole", "action", "passage", "clause"):
            if mode == "whole":
                spans = [[0, len(text)]]
            elif mode == "clause":
                spans = [x[8:10] for x in items]
            else:
                spans = [
                    u["span"]
                    for u in data["mentions"]
                    if (mode != "action" or u["actions"])
                    and any(u["span"][0] <= x[1] < x[2] <= u["span"][1] for x in items)
                ]
            excerpt, kept, cost = mask(text, items, spans)
            for stage, tick in [
                ("arrival", int(r["received"])),
                ("final", max(int(y["received"]) for y in reports)),
                ("later", 31),
            ]:
                seen = {
                    y["id"]
                    for y in reports
                    if y["id"] != src and int(y["received"]) <= tick
                }
                result = read(excerpt, kept, seen, 5)
                assert result["decision"] is None
                predictions.append(
                    [
                        mode,
                        stage,
                        src,
                        tick,
                        cost,
                        len(data["mentions"]),
                        len(data["relative"]),
                        result,
                    ]
                )
    (out / "observations.json").write_text(json.dumps(predictions))
    with (notes / "temporal-agreement/routes-key.csv").open() as f:
        keys = {r["id"]: r for r in csv.DictReader(f)}
    agg = defaultdict(Counter)
    for mode, stage, src, tick, cost, length, links, result in predictions:
        p = result["pattern"]
        q = keys[src]["pattern"]
        chars = list(zip(p, q, strict=True))
        agg[mode, stage].update(
            reports=1,
            relay=int(src != keys[src]["origin"]),
            units=length,
            relative=links,
            characters=cost,
            needed=sum(x != "?" for x in q),
            preserved=sum(a == b != "?" for a, b in chars),
            incorrect=sum(a != "?" and a != b for a, b in chars),
            exact=int(p == q),
            open=int("?" in p),
            conflict=int(result["conflict"]),
        )
    save(
        out / "identifiers.csv",
        [dict(arm=a, stage=t, **v) for (a, t), v in agg.items()],
    )
    clocks = defaultdict(Counter)
    with (out / "clocks.csv").open() as f:
        for r in csv.DictReader(f):
            projected = r["projected"]
            clocks[r["stage"]].update(
                pairs=1,
                open=int(r["open"]),
                receipt_differs=int(r["different"]),
                receipt_opposite=int(r["opposite"]),
                conditional_match=int(projected == r["reference"]),
                wrong=int(bool(projected) and projected != r["reference"]),
            )
    save(out / "comparison.csv", [dict(stage=t, **v) for t, v in clocks.items()])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
