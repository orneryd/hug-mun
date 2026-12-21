"""Separate read-only grading of the additional page."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from cursor import wire
from dialogue_pack import chats
from dual_pack import flatten, sources
from grade_cursor import bootstrap
from grade_spans import delivered, targets
from incident_cursor import grade
from inventory import addresses
from measure import save
from measure_fields import literals
from page import Reader
from topics import PAGE


def score(s, out):
    stats, details, hist, events = [defaultdict(Counter) for _ in range(4)]
    dataset = {scope: (turns, meta) for scope, turns, meta in chats(s, True)}
    with (s / "field-observations-v1/final/fields.jsonl").open() as f:
        for graph in map(json.loads, f):
            scope = graph["scope"]
            turns, meta = dataset.pop(scope)
            index, docs = addresses(turns)
            fees = {
                k: len(wire([k, t["role"], t["time_anchor"], t["content"]]))
                for k, t in docs.items()
            }
            room = sum(fees.values()) // 2
            r = Reader(s / "chain-reader-v1/final/chains", scope)
            parent = {a: u for u, a in zip(r.keys, r.replies, strict=True) if a}
            values = defaultdict(set)
            for x in graph["values"]:
                values[x[0]].add(tuple(x[3:5]))
            corrected = json.loads(
                (s / "event-spans-v1/corrected" / scope / "rubrics.json").read_text()
            )
            tasks = [
                (cat, q, alt)
                for cat, qs in ast.literal_eval(meta).items()
                for q, alt in zip(qs, corrected[cat], strict=True)
            ]
            pages = json.loads((out / "pages" / (scope + ".json")).read_text())
            for (cat, q, alt), packet in zip(tasks, pages, strict=True):
                raw = q.get("source_chat_ids")
                assert (
                    raw == alt.get("source_chat_ids")
                    and q["question"] == alt["question"]
                )
                status, refs = sources(raw, index)
                need = (
                    {index[x][0] for x in flatten(raw)}
                    if status in ("valid", "nonuser")
                    else set()
                )
                choices = (
                    [set(index[i]) for i in set(flatten(raw))]
                    if status == "ambiguous"
                    else []
                )
                versions = [("original", q), ("corrected", alt)]
                panels = {}
                if status == "valid":
                    possible = set.union(*(values[k] for k in refs)) - literals(
                        [q["question"]]
                    )
                    for v, item in versions:
                        panels[v, "user_literal"] = {
                            x: [(k, 0, 0) for k in refs if x in values[k]]
                            for x in possible & literals(item["rubric"])
                        }
                elif status == "nonuser":
                    panels = targets(versions, need, docs, parent)
                base = set(packet["first"])
                assert (
                    len(base) == len(packet["first"])
                    and sum(fees[k] for k in base) <= room
                )
                outcomes = {}
                for arm in ("baseline", *packet["more"]):
                    page = [] if arm == "baseline" else packet["more"][arm]
                    extra = sum(fees[k] for k in page)
                    assert (
                        extra <= PAGE
                        and len(page) == len(set(page))
                        and base.isdisjoint(page)
                    )
                    seen = base | set(page)
                    events[arm].update(
                        n=1,
                        extra_bytes=extra,
                        added=len(page),
                        all_choices=int(
                            bool(choices) and all(opts <= seen for opts in choices)
                        ),
                        any_choice=int(
                            bool(choices) and all(opts & seen for opts in choices)
                        ),
                    )
                    if not need:
                        continue
                    ok = int(need <= seen)
                    outcomes[arm] = ok
                    for group in ("all", cat):
                        stats[arm, group].update(
                            n=1,
                            complete=ok,
                            found=len(need & seen),
                            required=len(need),
                            extra_bytes=extra,
                        )
                    for (v, m), panel in panels.items():
                        if panel:
                            got = sum(
                                delivered(loc, seen, {}) for loc in panel.values()
                            )
                            details[arm, v, m].update(
                                n=1,
                                complete=int(got == len(panel)),
                                found=got,
                                targets=len(panel),
                            )
                if need:
                    for group in ("all", "summarization", "event_ordering"):
                        for arm in (
                            "votes",
                            "size",
                            "simple",
                            "direct",
                            "links",
                            "matched",
                        ):
                            hist[scope][PAGE, arm + "_" + group, "ordinary"] += (
                                outcomes[arm] - outcomes["ordinary"]
                            ) * int(group in ("all", cat))
                        for control in ("size", "simple", "direct", "links"):
                            hist[scope][PAGE, "matched_" + group, control] += (
                                outcomes["matched"] - outcomes[control]
                            ) * int(group in ("all", cat))
    assert not dataset
    assert (
        stats["baseline", "all"]["complete"] == 1586
        and stats["baseline", "all"]["n"] == 1733
    )
    assert events["votes"]["n"] == 2000
    bootstrap(hist, out)
    save(
        out / "sources.csv", [dict(arm=a, group=g, **r) for (a, g), r in stats.items()]
    )
    save(
        out / "details.csv",
        [dict(arm=a, version=v, metric=m, **r) for (a, v, m), r in details.items()],
    )
    save(out / "cost.csv", [dict(arm=a, **r) for a, r in events.items()])
    grade(out)


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
