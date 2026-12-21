"""Quantify surface losses on the frozen walk, with no retrieval changes."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from dialogue_pack import chats
from dual_pack import sources
from measure import group_sources, save
from measure_fields import literals
from page import Reader
from sequence_score import chronology

from clips import field_page, pack, visible
from paths import quote


def render(texts, frames, paths, values, seq, challenges):
    group = defaultdict(list)
    for ix in seq:
        x = values[ix]
        group[x[0]].append(x)
    views = defaultdict(dict)
    for src, rows in group.items():
        text = texts[src]
        page = field_page(text, rows, challenges[src])
        assert page["decision"] is None and page["disputes"] == challenges[src]
        views["reserve"][src] = [(a, b) for a, b, _ in page["excerpts"]]
        views["fields"][src] = pack(text, rows)
        for mode in ("prefix", "context", "bare", "window"):
            views[mode][src] = [quote(text, frames[src], *paths[src], mode)[:2]]
    return views


def run(s, out, graph):
    tasks = {k: (turns, meta) for k, turns, meta in chats(s, True)}
    totals = defaultdict(Counter)
    diagnostic = defaultdict(Counter)
    with (s / "field-observations-v1/final/fields.jsonl").open() as f:
        for g in map(json.loads, f):
            k = g["scope"]
            turns, meta = tasks.pop(k)
            index = defaultdict(list)
            for j, t in enumerate(turns, 1):
                index[t["id"]].append(t["role"][0] + str(j))
            texts = {
                r["id"]: r["text"]
                for r in json.loads((out / "input" / (k + ".json")).read_text())[
                    "reports"
                ]
            }
            frames = json.loads((graph / "spans" / (k + ".json")).read_text())["spans"]
            values = g["values"]
            by_src = defaultdict(set)
            for x in values:
                by_src[x[0]].add(tuple(x[3:5]))
            records = json.loads((out / "orders" / (k + ".json")).read_text())
            corrected = json.loads(
                (s / "event-spans-v1/corrected" / k / "rubrics.json").read_text()
            )
            qs = [
                (cat, q, alt)
                for cat, series in ast.literal_eval(meta).items()
                for q, alt in zip(series, corrected[cat], strict=True)
            ]
            reader = Reader(s / "chain-reader-v1/final/chains", k)
            for i, ((cat, q, alt), record) in enumerate(zip(qs, records, strict=True)):
                state, refs = sources(q.get("source_chat_ids"), index)
                if cat == "event_ordering":
                    groups = group_sources(q, turns)
                    ref = q["rubric"]
                    cited = {
                        options[0]
                        for group in groups
                        for options in group
                        if len(options) == 1
                    }
                    walk = {reader.keys[j] for j in reader.orders["walk"][i, :96]}
                    for group in ["all", state]:
                        for mode, srcs in [("walk", cited & walk), ("oracle", cited)]:
                            view = {
                                src: [(0, len(texts[src]), texts[src])] for src in srcs
                            }
                            n, p = chronology(groups, ref, view)
                            diagnostic[group, mode].update(
                                n=1,
                                items=len(ref),
                                ordered=n,
                                possible=p,
                                complete=int(n == len(ref)),
                                none=int(not p),
                                all_possible=int(p == len(ref)),
                            )
                if state != "valid":
                    continue
                possible = set().union(*(by_src[x] for x in refs)) - literals(
                    [q["question"]]
                )
                if not possible:
                    continue
                order = record["fields"]["walk"]
                # The renderer sees only ranked source fields, not targets or cited IDs.
                for cap, seq in [(12, order[:12]), ("all", order)]:
                    displays = render(
                        texts, frames, record["spans"], values, seq, reader.challenges
                    )
                    for ver, m in [("original", q), ("corrected", alt)]:
                        target = possible & literals(m["rubric"])
                        if not target:
                            continue
                        for mode, view in displays.items():
                            found = set()
                            rows = 0
                            partial = 0
                            for j in seq:
                                x = values[j]
                                if visible(view[x[0]], x[1], x[2]):
                                    rows += 1
                                    partial += int(not visible(view[x[0]], x[8], x[9]))
                                    if x[0] in refs:
                                        found.add(tuple(x[3:5]))
                            lengths = [
                                sum(b - a for a, b in parts) for parts in view.values()
                            ]
                            assert max(lengths, default=0) <= 240
                            totals[ver, cap, mode].update(
                                n=1,
                                targets=len(target),
                                found=len(found & target),
                                complete=int(target <= found),
                                reports=len(view),
                                fields=len(seq),
                                visible=rows,
                                partial=partial,
                                chars=sum(lengths),
                            )
    assert not tasks
    save(
        out / "visible.csv",
        [dict(version=v, cap=c, mode=m, **row) for (v, c, m), row in totals.items()],
    )
    save(
        out / "ceiling.csv",
        [dict(group=g, mode=m, **row) for (g, m), row in diagnostic.items()],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
