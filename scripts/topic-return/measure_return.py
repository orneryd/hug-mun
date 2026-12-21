"""Compare sealed topic candidates and exact reconstructed reader material."""

import ast
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean

from dialogue_pack import stream
from dual_pack import flatten, sources
from identity_slots_dates import verify
from intact_score import paired
from measure import group_sources, save
from reader import load
from repeated_content import Content, reference, words
from sequence_score import chronology
from span_read import bag

from return_pack import RANKS, ordered, views


def compare_tables(out, table):
    coverage = []
    changes = []
    for group in ("all", "summary", "other"):
        rows = [
            r
            for r in table
            if r["assistant"]
            and (
                group == "all" or (r["cat"] == "summarization") == (group == "summary")
            )
        ]
        for stage in ("pool", "first16", "shown"):
            variants = {}
            for arm in RANKS:
                part = [r for r in rows if r["arm"] == arm]
                variants[arm] = {r["name"]: r[stage] / r["assistant"] for r in part}
                coverage.append(
                    {
                        "group": group,
                        "stage": stage,
                        "method": arm,
                        "questions": len(part),
                        "expected": sum(r["assistant"] for r in part),
                        "found": sum(r[stage] for r in part),
                        "complete": sum(r[stage] == r["assistant"] for r in part),
                        "mean": mean(variants[arm].values()),
                    }
                )
            for x, y in (
                ("previous", "plain"),
                ("plain", "feedback"),
                ("previous", "feedback"),
                ("previous", "guided"),
                ("feedback", "guided"),
                ("flat", "guided"),
            ):
                before, after = variants[x], variants[y]
                changes.append(
                    {
                        "group": group,
                        "stage": stage,
                        "before": x,
                        "after": y,
                        **paired({k: (before[k], after[k]) for k in after}),
                    }
                )
    save(out / "pool.csv", coverage)
    save(out / "changes.csv", changes)
    packets = []
    effects = []
    for version in ("original", "corrected"):
        for arm in RANKS:
            part = [r for r in table if r["arm"] == arm]
            seq = [r for r in part if r["targets"]]
            assert (
                len(seq) == 200
                and len(part) == 2000
                and sum(r["mapped"] for r in part) == 1733
            )
            usage = {
                "version": version,
                "method": arm,
                "n": len(part),
                "cap": max(r["chars"] for r in part),
                "tokens": sum(r["tokens"] for r in part),
                "complete": sum(r["all"] for r in part),
                "userOnly": sum(r["all"] for r in part if not r["assistant"]),
                "ordered": sum(r["ordered"] for r in seq),
                "sequences": sum(r["ordered"] == r["targets"] for r in seq),
            }
            for attr in ("content", "user", "assistant", "rotated"):
                vals = [r[version + attr] for r in part if version + attr in r]
                usage[attr + "N"] = len(vals)
                usage[attr] = mean(vals)
            packets.append(usage)
        for field in ("content", "user", "assistant", "rotated"):
            col = version + field
            scores = {
                m: {r["name"]: r[col] for r in table if r["arm"] == m and col in r}
                for m in RANKS
            }
            for x, y in (
                ("previous", "plain"),
                ("plain", "feedback"),
                ("previous", "guided"),
                ("flat", "guided"),
            ):
                effects.append(
                    {
                        "version": version,
                        "metric": field,
                        "before": x,
                        "after": y,
                        **paired({k: (scores[x][k], scores[y][k]) for k in scores[y]}),
                    }
                )
    save(out / "packets.csv", packets)
    save(out / "effects.csv", effects)


def run(s, notes, trace, dialogue, out):
    verify(notes, out, "rank-seal.csv", "topic-return")
    verify(notes, out, "seal.csv", "topic-return")
    verify(notes, dialogue, "rank-seal.csv", "dialogue-links")
    lookup = Content(s, s / "event-spans-v1", s / "selective-open-v1/trial")
    table = []
    for scope, turns, labels, bank, docs, records in stream(
        s, notes, trace, dialogue, True
    ):
        index = defaultdict(list)
        for j, t in enumerate(turns, 1):
            index[t["id"]].append(("u" if t["role"] == "user" else "a") + str(j))
        tasks = [
            (cat, t) for cat, items in ast.literal_eval(labels).items() for t in items
        ]
        layout = load(out / "pack" / (scope + ".json"))
        ranks = load(out / "rank" / (scope + ".json"))
        for (cat, t), (name, q, old, previous, cap), row in zip(
            tasks, records, ranks, strict=True
        ):
            kind, query, primary, alt, _ = lookup.targets[name]
            assert (
                cat == kind and t["question"] == q and primary == reference(t["rubric"])
            )
            _, _, contrast, alt_other, _ = lookup.targets[lookup.other[name]]
            raw = t.get("source_chat_ids")
            status, users = sources(raw, index)
            assistants = set()
            if status == "nonuser":
                cited = {index[z][0] for z in flatten(raw)}
                assistants = {k for k in cited if k.startswith("a")}
                users = cited - assistants
            wanted = {"u" + str(int(k[1:]) - 1) for k in assistants}
            refs = users | assistants
            available = words(bank, users)
            reply = set().union(
                *(bag(turns[int(k[1:]) - 1]["content"]) for k in assistants)
            )
            plan = layout[name]
            orders = ordered(previous, row)
            for m, view, size, bill in views(bank, old, docs, plan, cap):
                assert (view.keys() & assistants) == {
                    "a" + str(int(k[1:]) + 1) for k in set(plan["orders"][m]) & wanted
                }
                rec = {
                    "name": name,
                    "arm": m,
                    "cat": cat,
                    "mapped": int(bool(refs)),
                    "assistant": len(wanted),
                    "pool": len(wanted.intersection(orders[m])),
                    "first16": len(wanted.intersection(orders[m][:16])),
                    "shown": len(assistants & view.keys()),
                    "all": int(bool(refs) and refs <= view.keys()),
                    "chars": size,
                    "tokens": bill,
                    "ordered": 0,
                    "targets": 0,
                }
                if cat == "event_ordering":
                    groups = group_sources(t, turns)
                    rec["ordered"] = chronology(groups, t["rubric"], view)[0]
                    rec["targets"] = len(t["rubric"])
                a = words(view, users)
                b = words(view, assistants)
                for version, rubric, other in (
                    ("original", primary, contrast),
                    ("corrected", alt, alt_other),
                ):
                    for field, goal, src, found in (
                        ("content", rubric, available | reply, a | b),
                        ("user", rubric, available, a),
                        ("assistant", rubric, reply, b),
                        ("rotated", other, reply, b),
                    ):
                        valid = (goal - query) & src
                        if valid:
                            rec[version + field] = len(valid & found) / len(valid)
                table.append(rec)
        print(scope, flush=True)
    assert len(table) == 2000 * len(RANKS)
    columns = sorted(set().union(*(r.keys() for r in table)))
    save(out / "scores.csv", [{k: r.get(k, "") for k in columns} for r in table])
    compare_tables(out, table)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
