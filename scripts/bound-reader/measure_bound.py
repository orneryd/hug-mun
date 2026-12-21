"""Blind orders must be saved before running the evaluation."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from assess import interval
from dialogue_pack import chats
from dual_pack import sources
from grade import clocks
from measure import save
from measure_fields import literals

from bound_search import ARMS

CAPS = (1, 3, 6, 12, 24, 48, "all")


def run(s, notes, out):
    queries = {k: (turns, labels) for k, turns, labels in chats(s, True)}
    counters = defaultdict(Counter)
    changes = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    detail = []
    follow = defaultdict(Counter)
    tail = []
    lookup = Counter()
    with (s / "field-observations-v1/final/fields.jsonl").open() as source:
        for graph in map(json.loads, source):
            k = graph["scope"]
            turns, labels = queries.pop(k)
            index = defaultdict(list)
            for j, t in enumerate(turns, 1):
                index[t["id"]].append(t["role"][0] + str(j))
            native = json.loads((out / "input" / (k + ".json")).read_text())
            corrected = json.loads(
                (s / "event-spans-v1/corrected" / k / "rubrics.json").read_text()
            )
            tasks = [
                (q, alt)
                for c, qs in ast.literal_eval(labels).items()
                for q, alt in zip(qs, corrected[c], strict=True)
            ]
            reader = json.loads((out / "bound" / (k + ".json")).read_text())
            extras = json.loads((out / "more" / (k + ".json")).read_text())
            addresses = defaultdict(set)
            values = graph["values"]
            for src, _, _, u, v, *_ in values:
                addresses[src].add((u, v))
            for i, ((q, alt), answer, raw) in enumerate(
                zip(tasks, reader["answers"], native["questions"], strict=True), 1
            ):
                assert q["question"] == alt["question"] == raw["text"] and q.get(
                    "source_chat_ids"
                ) == alt.get("source_chat_ids")
                rank = answer["ranking"]
                assert all(
                    sorted(order) == sorted(rank["order"]) for order in rank.values()
                )
                status, refs = sources(q.get("source_chat_ids"), index)
                lookup[status] += 1
                if status != "valid":
                    continue
                possible = set().union(*(addresses[x] for x in refs)) - literals(
                    [q["question"]]
                )
                for ver, meta in [("original", q), ("corrected", alt)]:
                    target = possible & literals(meta["rubric"])
                    if not target:
                        continue
                    row = {
                        "scope": k,
                        "question": i,
                        "version": ver,
                        "targets": len(target),
                        "available": len(rank["order"]),
                        "whole": int(answer["eligible"] == len(native["reports"])),
                    }
                    for arm in ARMS:
                        seq = rank[arm]
                        seen = {}
                        for j, ix in enumerate(seq, 1):
                            x = values[ix]
                            if x[0] in refs and tuple(x[3:5]) in target:
                                seen.setdefault(tuple(x[3:5]), j)
                        row[arm] = max(seen.values()) if len(seen) == len(target) else 0
                        for cap in CAPS:
                            shown = seq if cap == "all" else seq[:cap]
                            hits = sum(pos <= len(shown) for pos in seen.values())
                            others = sum(
                                values[ix][0] not in refs
                                or tuple(values[ix][3:5]) not in target
                                for ix in shown
                            )
                            counters[ver, arm, cap].update(
                                eligible=1,
                                targets=len(target),
                                complete=int(hits == len(target)),
                                found=hits,
                                displayed=len(shown),
                                unmatched=others,
                                full_fields=int(len(shown) == len(seq)),
                                complete_partial=int(
                                    hits == len(target) and len(shown) < len(seq)
                                ),
                            )
                    initial = set(rank["bound"])
                    for cap in [24, 48, 96, 192]:
                        prior = None
                        for name, ids in extras[i - 1]["arms"].items():
                            shown = ids[:cap]
                            hits = set()
                            outside = set()
                            for j in shown:
                                x = values[j]
                                pair = tuple(x[3:5])
                                if x[0] in refs and pair in target:
                                    hits.add(pair)
                                    if j not in initial:
                                        outside.add(pair)
                            full = int(hits == target)
                            if name == "continue_queue":
                                prior = full
                            assert prior is not None
                            follow[ver, name, cap].update(
                                eligible=1,
                                complete=full,
                                targets=len(target),
                                found=len(hits),
                                outside=len(outside),
                                offered=len(shown),
                                wins=int(full > prior),
                                losses=int(full < prior),
                                full_history=int(len(shown) == len(values)),
                            )
                    pool = {
                        name: {
                            tuple(values[j][3:5]) for j in ids if values[j][0] in refs
                        }
                        for name, ids in extras[i - 1]["arms"].items()
                    }
                    remaining = target - pool["continue_queue"]
                    for unit, num in sorted(remaining):
                        matches = [
                            j
                            for j, x in enumerate(values)
                            if x[0] in refs and tuple(x[3:5]) == (unit, num)
                        ]
                        verbs = {
                            v[2]
                            for f in answer["request"]["actions"]
                            for v in f.get("action", [])
                        }
                        tail.append(
                            {
                                "scope": k,
                                "position": i,
                                "version": ver,
                                "dimension": unit.split("@")[0].split("-")[0],
                                "matches": len(matches),
                                "in_initial": sum(j in initial for j in matches),
                                "term": sum(
                                    bool(
                                        set(answer["request"]["terms"])
                                        & set(values[j][5])
                                    )
                                    for j in matches
                                ),
                                "verb": sum(
                                    bool(
                                        verbs
                                        & {
                                            v[2]
                                            for v in reader["frames"][j]["roles"].get(
                                                "action", []
                                            )
                                        }
                                    )
                                    for j in matches
                                ),
                                "indexed": int((unit, num) in pool["indexed"]),
                            }
                        )
                    for control in ARMS[:-1]:
                        d = int(0 < row["bound"] <= 12) - int(0 < row[control] <= 12)
                        row["vs_" + control] = d
                        cell = changes[ver, control][k]
                        cell[0] += d
                        cell[1] += 1
                    detail.append(row)
    assert not queries and sum(lookup.values()) == 2000
    save(
        out / "supplement.csv",
        [dict(version=v, arm=a, cap=c, **x) for (v, a, c), x in follow.items()],
    )
    save(out / "tail.csv", tail)
    save(out / "mapping.csv", [dict(sorted(lookup.items()))])
    save(out / "depth.csv", detail)
    save(
        out / "coverage.csv",
        [
            dict(version=v, arm=a, cap=c, **stats)
            for (v, a, c), stats in counters.items()
        ],
    )
    paired = []
    for (ver, control), sample in changes.items():
        lo, hi = interval(sample)
        cases = [r["vs_" + control] for r in detail if r["version"] == ver]
        paired.append(
            {
                "version": ver,
                "control": control,
                "eligible": len(cases),
                "wins": cases.count(1),
                "losses": cases.count(-1),
                "lo": lo,
                "hi": hi,
            }
        )
    save(out / "paired.csv", paired)
    clocks(notes, out)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
