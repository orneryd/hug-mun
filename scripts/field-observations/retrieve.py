"""Rank report-backed leads without consulting labels or establishing truth."""

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

from activity import family, roles
from measure import sha
from measured_spans import local, topics
from prepare_stream import PAIR
from reply_score import tables


def bindings(reports, disputes):
    links = defaultdict(list)
    slots = defaultdict(list)
    for j, (new, prior, key) in enumerate(disputes):
        for r in {new, prior}:
            assert key in {f["key"] for f in reports[r]["fields"]}
            links[r].append(j)
            for m in PAIR.finditer(reports[r]["text"]):
                if " ".join((m[1] + " " + m[2]).lower().split()) == key:
                    a, b = m.span(3)
                    slots[r].append((a, b - len(m[3]) + len(m[3].rstrip(",")), j))
    return links, slots


def describe(i, x, text, frames, a, b, qt, types, slots):
    src, lo, hi, unit, val, _, qual, heads, left, right, raw = x
    assert a <= lo < hi <= b and left <= lo < hi <= right and text[lo:hi] == raw
    start, end = max(left, a), min(right, b)
    near = set(local(text[start:end], lo - start, hi - start))
    spans = [[p, q] for p, q in heads if start <= p < q <= end]
    nouns = topics(" ".join(text[p:q] for p, q in spans))
    verbs = []
    for j, (u, v, p, q, _, actor, obj, flags) in enumerate(frames):
        if u <= lo < hi <= v and start <= p < q <= end:
            args = [
                t if t and start <= t[0] < t[1] <= end else [] for t in (actor, obj)
            ]
            verbs.append([j, p, q, *args, flags])
    actions = topics(" ".join(text[p:q] for _, p, q, *_ in verbs))
    features = [
        2 * int(family(unit) in types),
        len(near & qt),
        len(nouns & qt),
        len(actions & qt),
    ]
    return {
        "index": i,
        "source": src,
        "span": [lo, hi],
        "unit": unit,
        "value": val,
        "qualified": bool(qual),
        "partial_year": unit == "calendar" and val.startswith("?"),
        "heads": spans,
        "actions": verbs,
        "challenges": [j for u, v, j in slots if (u, v) == (lo, hi)],
        "features": features,
        "status": "unverified",
    }


def rank(question, windows, reports, graph, frames, by_source, links, slots):
    qt, types = topics(question), roles(question)
    full = []
    visible = []
    alerts = {}
    assert len(windows) == len({x[0] for x in windows}) == 24
    for src, a, b, _ in windows:
        text = reports[src]["text"]
        assert 0 <= a <= b <= len(text) and b - a <= 240
        if links[src]:
            alerts[src] = links[src]
        for i in by_source[src]:
            full.append(i)
            x = graph["values"][i]
            if a <= x[1] and x[2] <= b:
                visible.append(
                    describe(i, x, text, frames[src], a, b, qt, types, slots[src])
                )
    ordered = sorted(visible, key=lambda x: -sum(x["features"]))
    best = sum(ordered[0]["features"]) if ordered else 0
    winners = [x["index"] for x in ordered if best and sum(x["features"]) == best]
    return {
        "reports": full,
        "visible": [x["index"] for x in visible],
        "local": [
            x["index"] for x in sorted(visible, key=lambda x: -x["features"][1])[:3]
        ],
        "typed": [x["index"] for x in ordered[:3]],
        "tied": winners,
        "review": "no_signal"
        if not winners
        else "alternatives"
        if len(winners) > 1
        else "candidate",
        "rows": ordered[:3],
        "dispute_links": alerts,
        "windows": [w[:3] for w in windows],
    }


def run(s, notes, out):
    prior = s / "action-rows-v1/replay"
    saved = notes / "action-rows"
    assert (
        sha(prior / "selected.jsonl") + "  selected.jsonl"
        in (saved / "hashes.txt").read_text().splitlines()
    )
    selected = tables(prior, "selected.jsonl")
    with (saved / "inventory.csv").open() as f:
        hashes = {x["scope"]: x["graph"] for x in csv.DictReader(f)}
    with (
        (out / "fields.jsonl").open() as data,
        (out / "answers.jsonl").open("x") as target,
    ):
        for graph in map(json.loads, data):
            k = graph["scope"]
            filename = k + ".json"
            file = prior / "spans" / filename
            assert sha(file) == hashes[k]
            old = json.loads(file.read_text())
            assert old["answers"] == graph["answers"], k
            raw = json.loads((out / "input" / filename).read_text())
            reports = {r["id"]: r for r in raw["reports"]}
            links, slots = bindings(reports, graph["disputes"])
            by_source = defaultdict(list)
            for i, x in enumerate(graph["values"]):
                by_source[x[0]].append(i)
            for indexes in by_source.values():
                indexes.sort(key=lambda i: graph["values"][i][1:3])
            answers = [
                rank(
                    q["text"],
                    ref["window_vote"][:24],
                    reports,
                    graph,
                    old["spans"],
                    by_source,
                    links,
                    slots,
                )
                for q, ref in zip(raw["questions"], selected.pop(k), strict=True)
            ]
            print(
                json.dumps({"scope": k, "answers": answers}, separators=(",", ":")),
                file=target,
            )
    assert not selected
    print(sha(out / "answers.jsonl"))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
