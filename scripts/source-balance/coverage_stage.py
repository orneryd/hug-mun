"""Open labels only after locking every routing decision and source span."""

import ast
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean

from clauses import csv_rows
from contained import decode
from dialogue_pack import stream
from dual_pack import flatten, sources
from identity_slots_dates import verify
from intact_score import paired
from legend import cost
from measure import group_sources, save, sha
from reader import load
from repeated_content import Content, reference, words
from sequence_score import chronology
from span_read import bag

from exchange_pack import ARMS, unpack

MEASURES = ("content", "user", "assistant", "rotated")
VERSIONS = ("original", "corrected")
METHODS = ("baseline", "plain", *ARMS, "linked", "guard")


def history(topic):
    path = topic / "scores.csv"
    assert (
        sha(path) == "c17f8a698640ef0ff3be4daa8b386af397a2852bdc1a758f71713b5611b7161e"
    )
    result = defaultdict(dict)
    for row in csv_rows(path):
        method = {"guided": "baseline", "plain": "plain"}.get(row["arm"])
        if not method:
            continue
        result[method][row["name"]] = {
            k: (
                v
                if k in {"cat", "name", "arm"}
                else float(v)
                if k.startswith(VERSIONS)
                else int(v)
            )
            for k, v in row.items()
            if v != ""
        }
        result[method][row["name"]]["arm"] = method
    return result


def summary(table, active, out):
    packets = []
    changes = []
    splits = []
    for group in ("all", "summary", "other"):
        grouped = {
            m: {
                k: r
                for k, r in table[m].items()
                if group == "all"
                or (r["cat"] == "summarization") == (group == "summary")
            }
            for m in METHODS
        }
        for method, rows in grouped.items():
            sub = [r for r in rows.values() if r["assistant"]]
            if group == "summary":
                assert len(sub) == 163 and sum(r["assistant"] for r in sub) == 1848
            if group == "all":
                assert (
                    len(rows) == 2000
                    and len(sub) == 289
                    and sum(r["mapped"] for r in rows.values()) == 1733
                )
            for split in ("100K", "500K", "1M", "10M", "total"):
                selected = [
                    r
                    for k, r in rows.items()
                    if split == "total" or k.startswith(split + "-")
                ]
                fields = (
                    "mapped",
                    "all",
                    "assistant",
                    "pool",
                    "first16",
                    "shown",
                    "ordered",
                    "targets",
                )
                values = {f: sum(r[f] for r in selected) for f in fields}
                splits.append(
                    {
                        "group": group,
                        "method": method,
                        "split": split,
                        "questions": len(selected),
                        "routed": sum(r["name"] in active for r in selected),
                        **values,
                        "every_reply": sum(
                            0 < r["assistant"] == r["shown"] for r in selected
                        ),
                    }
                )
            for version in VERSIONS:
                record = {
                    "group": group,
                    "version": version,
                    "method": method,
                    "n": len(rows),
                    "max_chars": max(r["chars"] for r in rows.values()),
                    "tokens": sum(r["tokens"] for r in rows.values()),
                    "recall_n": len(sub),
                    "recall": mean(r["recall"] for r in sub),
                }
                for field in MEASURES:
                    v = [
                        r[version + field]
                        for r in rows.values()
                        if version + field in r
                    ]
                    record[field + "_n"] = len(v)
                    record[field] = mean(v)
                packets.append(record)
        for before, after in [
            ("baseline", "guided"),
            ("prior_pool", "guided"),
            ("flat", "guided"),
            ("hybrid", "guided"),
            ("guided", "expand"),
            ("guided", "long"),
            ("guided", "user"),
            ("plain", "guided"),
            ("baseline", "linked"),
            ("baseline", "guard"),
        ]:
            for field in ["recall", *["original" + f for f in MEASURES]]:
                a, b = grouped[before], grouped[after]
                assert a.keys() == b.keys()
                vals = {k: (r[field], b[k][field]) for k, r in a.items() if field in r}
                assert len(vals) == sum(field in r for r in b.values())
                changes.append(
                    {
                        "group": group,
                        "before": before,
                        "after": after,
                        "measure": field,
                        **paired(vals),
                    }
                )
    save(out / "stages.csv", splits)
    save(out / "coverage.csv", packets)
    save(out / "changes.csv", changes)


def run(s, notes, trace, dialogue, topic, out):
    for seal in ("routes-seal.csv", "pack-seal.csv", "preserve-seal.csv"):
        verify(notes, out, seal, "source-balance")
    verify(notes, topic, "seal.csv", "topic-return")
    table = history(topic)
    active = set()
    lookup = Content(s, s / "event-spans-v1", s / "selective-open-v1/trial")
    for scope, turns, labels, bank, docs, records in stream(
        s, notes, trace, dialogue, True
    ):
        f = scope + ".json"
        layouts = load(out / "pack" / f)
        ranks = load(out / "wide" / f)
        support = load(out / "preserve" / f)
        index = defaultdict(list)
        for j, t in enumerate(turns, 1):
            index[t["id"]].append(("u" if t["role"] == "user" else "a") + str(j))
        tasks = [
            (cat, t) for cat, items in ast.literal_eval(labels).items() for t in items
        ]
        for (cat, t), (name, q, old, _, cap) in zip(tasks, records, strict=True):
            prev = table["baseline"][name]
            assert cat == prev["cat"] and t["question"] == q and prev["tokens"] <= cap
            if name not in layouts:
                for m in METHODS[2:]:
                    table[m][name] = dict(prev, arm=m)
                continue
            active.add(name)
            kind, query, primary, alt, _ = lookup.targets[name]
            assert kind == cat and primary == reference(t["rubric"])
            other, other_alt = lookup.targets[lookup.other[name]][2:4]
            ids = t.get("source_chat_ids")
            status, users = sources(ids, index)
            assistants = set()
            if status == "nonuser":
                cited = {index[z][0] for z in flatten(ids)}
                assistants = {k for k in cited if k.startswith("a")}
                users = cited - assistants
            refs = users | assistants
            wanted = {"u" + str(int(k[1:]) - 1) for k in assistants}
            assert (
                len(wanted) == prev["assistant"] and int(bool(refs)) == prev["mapped"]
            )
            available = words(bank, users)
            reply = set().union(
                *(bag(turns[int(k[1:]) - 1]["content"]) for k in assistants)
            )
            for m in METHODS[2:]:
                if m in ("linked", "guard"):
                    clip = support[name]
                    if m == "guard" and clip["guard"]:
                        table[m][name] = dict(prev, arm=m)
                        continue
                    order = ranks[name]["guided"]
                    text, view = decode(
                        bank, old, docs, clip["meta"], clip["plan"], "focused"
                    )
                    chars, tokens = len(text), cost(text)
                    assert (
                        chars <= 32000
                        and tokens <= cap
                        and {row[0] for row in old["rows"]} <= view.keys()
                    )
                else:
                    order = ranks[name][ARMS[m][0]]
                    slots = layouts[name][m]
                    assert [slot[0] for slot in slots] == order[: len(slots)]
                    view, chars, tokens = unpack(docs, slots, cap)
                row = {
                    "name": name,
                    "cat": cat,
                    "arm": m,
                    "chars": chars,
                    "tokens": tokens,
                    "mapped": int(bool(refs)),
                    "all": int(bool(refs) and refs <= view.keys()),
                    "assistant": len(wanted),
                    "pool": len(wanted.intersection(order)),
                    "first16": len(wanted.intersection(order[:16])),
                    "shown": len(assistants & view.keys()),
                    "ordered": 0,
                    "targets": prev["targets"],
                }
                if cat == "event_ordering":
                    row["ordered"] = chronology(
                        group_sources(t, turns), t["rubric"], view
                    )[0]
                a, b = words(view, users), words(view, assistants)
                for version, rubric, rotated in (
                    ("original", primary, other),
                    ("corrected", alt, other_alt),
                ):
                    for field, goal, src, found in (
                        ("content", rubric, available | reply, a | b),
                        ("user", rubric, available, a),
                        ("assistant", rubric, reply, b),
                        ("rotated", rotated, reply, b),
                    ):
                        valid = (goal - query) & src
                        if valid:
                            row[version + field] = len(valid & found) / len(valid)
                table[m][name] = row
        print(scope, flush=True)
    rows = []
    for data in table.values():
        for r in data.values():
            if r["assistant"]:
                r["recall"] = r["shown"] / r["assistant"]
            rows.append(r)
    assert (
        len({(r["arm"], r["name"]) for r in rows}) == len(rows) == 2000 * len(METHODS)
    )
    fields = sorted(set().union(*(row.keys() for row in rows)))
    save(out / "scores.csv", [{k: r.get(k, "") for k in fields} for r in rows])
    summary(table, active, out)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
