"""Expose alternatives in stable, source-first pages. No factual promotion."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from activity import roles
from measure import save
from measured_spans import topics
from prepare_stream import PAIR
from reply_score import tables

from retrieve import bindings, describe


def competing(text):
    items = defaultdict(list)
    for m in PAIR.finditer(text):
        key = " ".join((m[1] + " " + m[2]).lower().split())
        raw = m[3].rstrip(",")
        items[key].append((m.start(3), m.start(3) + len(raw), raw.lower()))
    return {
        k: [[a, b] for a, b, _ in rows]
        for k, rows in items.items()
        if len({v for _, _, v in rows}) > 1
    }


def project(q, answer, graph, fields, frames, reports, slots, coexisting):
    by_source = defaultdict(list)
    for i, src, lo, hi, unit, value, qualified, quote in fields:
        x = graph["values"][i]
        assert (
            x[:5] == [src, lo, hi, unit, value] and x[6] == qualified and x[10] == quote
        )
        by_source[src].append(i)
    focus, types = topics(q), roles(q)
    rows = []
    for src, a, b in answer["windows"]:
        here = []
        for i in by_source[src]:
            x = graph["values"][i]
            if a <= x[1] and x[2] <= b:
                row = describe(
                    i,
                    x,
                    reports[src]["text"],
                    frames[src],
                    a,
                    b,
                    focus,
                    types,
                    slots[src],
                )
                row["quote"] = x[10]
                row["within_report"] = [
                    key
                    for key, spans in coexisting.get(src, {}).items()
                    if row["span"] in spans
                ]
                here.append(row)
        here.sort(key=lambda r: (-sum(r["features"]), *r["span"]))
        rows.extend(here)
    assert sorted(x["index"] for x in rows) == sorted(answer["visible"])
    return {
        "pages": [rows[i : i + 3] for i in range(0, len(rows), 3)],
        "disputes": {
            k: [graph["disputes"][j] for j in js]
            for k, js in answer["dispute_links"].items()
        },
        "review_offsets": {
            src: coexisting[src] for src, *_ in answer["windows"] if coexisting.get(src)
        },
        "windows": answer["windows"],
        "report_order": sorted(
            (src for src, _, _ in answer["windows"]), key=lambda s: int(s[1:])
        ),
        "decision": None,
    }


def run(s, frozen, out):
    answers = tables(frozen, "answers.jsonl")
    flow = Counter()
    with (out / "fields.jsonl").open() as data, (out / "pages.jsonl").open("x") as f:
        for graph in map(json.loads, data):
            k = graph["scope"]
            raw = json.loads((out / "input" / (k + ".json")).read_text())
            reports = {r["id"]: r for r in raw["reports"]}
            coexisting = {
                src: c for src, r in reports.items() if (c := competing(r["text"]))
            }
            flow.update(multiple_sources=len(coexisting), reports=len(reports))
            _, slots = bindings(reports, graph["disputes"])
            frames = json.loads(
                (s / "action-rows-v1/replay/spans" / (k + ".json")).read_text()
            )["spans"]
            queries = json.loads((out / (k + ".rows")).read_text())
            results = []
            for q, a, fields in zip(
                raw["questions"], answers.pop(k), queries, strict=True
            ):
                item = project(
                    q["text"], a, graph, fields, frames, reports, slots, coexisting
                )
                rows = [r for page in item["pages"] for r in page]
                flow.update(
                    questions=1,
                    empty=int(not rows),
                    rows=len(rows),
                    pages=len(item["pages"]),
                    flagged_sources=len(item["review_offsets"]),
                    flagged_fields=sum(bool(r["within_report"]) for r in rows),
                    disputed=sum(bool(r["challenges"]) for r in rows),
                )
                results.append(item)
            print(
                json.dumps({"scope": k, "answers": results}, separators=(",", ":")),
                file=f,
            )
    assert not answers
    save(out / "follow.csv", [dict(sorted(flow.items()))])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
