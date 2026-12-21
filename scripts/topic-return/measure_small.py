"""Evaluate compact options and verify the unmodified packet control."""

import ast
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean

from contained import decode
from dialogue_pack import stream
from dual_pack import flatten, sources
from identity_slots_dates import verify
from intact_score import paired
from legend import cost
from measure import group_sources, save
from reader import load
from repeated_content import Content, words
from sequence_score import chronology
from span_read import bag

from one_reply import CANDIDATES


def scorer(cap, users, aids, available, replies, query, rubric, alt, cat, t, turns):
    def metrics(text, view):
        size = cost(text)
        assert len(text) <= 32000 and size <= cap
        source = users | aids
        row = {
            "complete": int(bool(source) and source <= view.keys()),
            "seen": len(aids & view.keys()),
            "tokens": size,
            "chars": len(text),
            "answers": sum(k.startswith("a") for k in view),
        }
        left, right = words(view, users), words(view, aids)
        for v, goal in (("original", rubric), ("corrected", alt)):
            for k, src, hit in (
                ("content", available | replies, left | right),
                ("user", available, left),
                ("reply", replies, right),
            ):
                target = (goal - query) & src
                if target:
                    row[v + k] = len(target & hit) / len(target)
        if cat == "event_ordering":
            row["ordered"] = chronology(group_sources(t, turns), t["rubric"], view)[0]
            row["full"] = int(row["ordered"] == len(t["rubric"]))
        return row

    return metrics


def run(s, notes, trace, dialogue, out):
    verify(notes, out, "compact-seal.csv", "topic-return")
    verify(notes, dialogue, "rank-seal.csv", "dialogue-links")
    pages = load(out / "compact.json")
    targets = Content(s, s / "event-spans-v1", s / "selective-open-v1/trial")
    result = defaultdict(dict)
    for scope, turns, labels, bank, docs, records in stream(
        s, notes, trace, dialogue, True
    ):
        tasks = [
            (cat, t) for cat, items in ast.literal_eval(labels).items() for t in items
        ]
        by_id = defaultdict(list)
        for j, t in enumerate(turns, 1):
            by_id[t["id"]].append(("u" if t["role"] == "user" else "a") + str(j))
        for (cat, t), (name, q, old, _, cap) in zip(tasks, records, strict=True):
            item = pages.pop(name)
            assert t["question"] == q
            status, users = sources(t.get("source_chat_ids"), by_id)
            aids = set()
            if status == "nonuser":
                refs = {by_id[k][0] for k in flatten(t["source_chat_ids"])}
                aids = {k for k in refs if k.startswith("a")}
                users = refs - aids
            available = words(bank, users)
            replies = set().union(
                *(bag(turns[int(k[1:]) - 1]["content"]) for k in aids)
            )
            _, query, rubric, alt, _ = targets.targets[name]

            metrics = scorer(
                cap, users, aids, available, replies, query, rubric, alt, cat, t, turns
            )
            base = metrics(*decode(bank, old, docs, {}, {}, "history"))
            result["history"][name] = base
            for m in CANDIDATES:
                for limit in ("1", "3"):
                    arm = m + limit
                    if limit not in item:
                        result[arm][name] = base
                        continue
                    meta = {
                        "clips": item["clips"],
                        "Joint": item["choices"][m],
                        "Flat": item["choices"][m],
                    }
                    row = metrics(
                        *decode(bank, old, docs, meta, item[limit], "focused")
                    )
                    assert row["answers"] == item[limit]["width"]
                    result[arm][name] = row
    assert (
        not pages
        and sum(r.get("ordered", 0) for r in result["history"].values()) == 769
    )
    stats = []
    changes = []
    for v in ("original", "corrected"):
        for m, rows in result.items():
            row = {
                "version": v,
                "method": m,
                "n": len(rows),
                "changed": sum(r["answers"] > 0 for r in rows.values()),
                "max_chars": max(r["chars"] for r in rows.values()),
            }
            for k in ("tokens", "answers", "seen", "complete", "ordered", "full"):
                row[k] = sum(r.get(k, 0) for r in rows.values())
            for k in ("content", "user", "reply"):
                vals = {
                    key: (result["history"][key][v + k], r[v + k])
                    for key, r in rows.items()
                    if v + k in r
                }
                row[k] = mean(b for a, b in vals.values())
                changes.append({"version": v, "method": m, "metric": k, **paired(vals)})
            stats.append(row)
    save(out / "small.csv", stats)
    save(out / "small-effects.csv", changes)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
