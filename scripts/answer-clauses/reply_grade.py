"""Read labels only after sealing graph choices, packet plans and local generations."""

import ast
import json
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean

from dialogue_pack import TITLE, stream
from dual_pack import flatten, sources
from identity_slots_dates import verify
from intact_score import paired
from local_reader import digest
from measure import group_sources, save
from reader import load
from repeated_content import Content, reference, words
from sequence_score import chronology
from span_read import bag

from clause_pack import METHODS, PILOT, packets

COMPARISONS = (
    ("guided", "after"),
    ("after", "before"),
    ("guided", "before"),
    ("opening", "clause"),
    ("before", "clause"),
    ("clause", "graph"),
    ("clause", "extend"),
    ("before", "extend"),
    ("guided", "graph"),
)


def fraction(goal, seen):
    return len(goal & seen) / len(goal) if goal else None


def contrast(table, a, b, field):
    u = table[a]
    v = table[b]
    assert u.keys() == v.keys()
    return paired(
        {
            k: (row[field], v[k][field])
            for k, row in u.items()
            if row[field] is not None and v[k][field] is not None
        }
    )


def grade_reader(out, targets):
    requests = load(out / "prompts.json")
    answers = [
        json.loads(v) for v in (out / "generation.jsonl").read_text().splitlines()
    ]
    scores = []
    contrasts = []
    for version, idx in (("original", 2), ("corrected", 3)):
        seen = set()
        metrics = defaultdict(dict)
        for r in answers:
            uid = r["uid"]
            item = requests[uid]
            assert digest(item["prompt"]) == r["prompt"] and uid not in seen
            seen.add(uid)
            name = item["name"]
            m = item["method"]
            _, question, _, _, _ = targets.targets[name]
            terms = targets.targets[name][idx] - question
            rotated = targets.targets[targets.other[name]][idx] - question
            text = r["text"].strip()
            truncated = r["stop"] == "length"
            withheld = not text or text.upper().startswith("UNKNOWN")
            claim = bag(text) - question if not (truncated or withheld) else set()
            evidence = bag(
                "\n".join(
                    line.split(" ", 1)[1]
                    for line in item["evidence"].removeprefix(TITLE).splitlines()
                    if line
                )
            )
            metrics[m][name] = {
                "recovery": fraction(terms, claim),
                "supported": fraction(terms, claim & evidence),
                "rotated": fraction(rotated, claim),
                "available": fraction(terms, evidence),
                "truncated": truncated,
                "withheld": withheld,
                "empty": not text,
                "unseen": len(claim - evidence),
                "terms": len(claim),
                "tokens": r["tokens"],
            }
        assert len(seen) == len(requests)
        for m in PILOT:
            group = list(metrics[m].values())
            data = {"version": version, "method": m, "n": len(group)}
            for field in (
                "truncated",
                "withheld",
                "empty",
                "terms",
                "unseen",
                "tokens",
            ):
                data[field] = sum(row[field] for row in group)
            for field in ("available", "recovery", "supported", "rotated"):
                vals = [row[field] for row in group if row[field] is not None]
                data[field + "_n"] = len(vals)
                data[field] = mean(vals) if vals else ""
            scores.append(data)
        for field in ("available", "recovery", "supported", "rotated"):
            contrasts.append(
                {
                    "version": version,
                    "metric": field,
                    **contrast(metrics, *PILOT, field),
                }
            )
    save(out / "reader.csv", scores)
    save(out / "reader-differences.csv", contrasts)


def run(s, notes, trace, dialogue, out):
    for file in ("seal.csv", "route-seal.csv", "reader-seal.csv"):
        verify(notes, out, file, "answer-clauses")
    verify(notes, dialogue, "rank-seal.csv", "dialogue-links")
    targets = Content(s, s / "event-spans-v1", s / "selective-open-v1/trial")
    grade_reader(out, targets)
    scores = defaultdict(lambda: defaultdict(dict))
    for scope, turns, labels, bank, docs, records in stream(
        s, notes, trace, dialogue, True
    ):
        tasks = [
            (cat, t) for cat, items in ast.literal_eval(labels).items() for t in items
        ]
        by_id = defaultdict(list)
        for j, t in enumerate(turns, 1):
            by_id[t["id"]].append(("u" if t["role"] == "user" else "a") + str(j))
        pages = load(out / "pack" / (scope + ".json"))
        for (cat, t), (name, q, old, _, cap) in zip(tasks, records, strict=True):
            assert t["question"] == q
            status, users = sources(t.get("source_chat_ids"), by_id)
            aids = set()
            if status == "nonuser":
                refs = {by_id[k][0] for k in flatten(t["source_chat_ids"])}
                aids = {k for k in refs if k.startswith("a")}
                users = refs - aids
            source = users | aids
            available = words(bank, users)
            replies = set().union(
                *(bag(turns[int(k[1:]) - 1]["content"]) for k in aids)
            )
            category, query, rubric, alt = targets.targets[name][:4]
            assert category == cat and reference(t["rubric"]) == rubric
            rotated, alt_rotated = targets.targets[targets.other[name]][2:4]
            for arm, view, chars, tokens, fallback in packets(
                docs, old, bank, pages.pop(name), cap
            ):
                left, right = words(view, users), words(view, aids)
                row = {
                    "name": name,
                    "category": cat,
                    "mapped": int(bool(source)),
                    "complete": int(bool(source) and source <= view.keys()),
                    "seen": len(aids & view.keys()),
                    "expected": len(aids),
                    "tokens": tokens,
                    "chars": chars,
                    "fallback": fallback,
                    "ordered": 0,
                    "full": 0,
                }
                if cat == "event_ordering":
                    row["ordered"] = chronology(
                        group_sources(t, turns), t["rubric"], view
                    )[0]
                    row["full"] = int(row["ordered"] == len(t["rubric"]))
                for v, goal, contrast_terms in (
                    ("original", rubric, rotated),
                    ("corrected", alt, alt_rotated),
                ):
                    values = {}
                    for field, src, hit in (
                        ("content", available | replies, left | right),
                        ("user", available, left),
                        ("reply", replies, right),
                        ("rotated", replies, right),
                    ):
                        terms = (contrast_terms if field == "rotated" else goal) - query
                        values[field] = fraction(terms & src, hit)
                    scores[v][arm][name] = {**row, **values}
        assert not pages
        print(scope, flush=True)
    totals = []
    effects = []
    categories = []
    for v, methods in scores.items():
        for arm in (*METHODS, "extend"):
            rows = list(methods[arm].values())
            assert len(rows) == 2000 and sum(r["mapped"] for r in rows) == 1733
            data = {
                "version": v,
                "method": arm,
                "cases": len(rows),
                "max_chars": max(r["chars"] for r in rows),
            }
            for field in (
                "fallback",
                "tokens",
                "complete",
                "expected",
                "seen",
                "ordered",
                "full",
            ):
                data[field] = sum(r[field] for r in rows)
            for field in ("content", "user", "reply", "rotated"):
                vals = [r[field] for r in rows if r[field] is not None]
                data[field + "_n"] = len(vals)
                data[field] = mean(vals)
            totals.append(data)
            if v == "original":
                for cat in sorted({r["category"] for r in rows}):
                    sub = [r for r in rows if r["category"] == cat]
                    categories.append(
                        {
                            "category": cat,
                            "method": arm,
                            **{
                                k: sum(r[k] for r in sub)
                                for k in ("mapped", "complete", "expected", "seen")
                            },
                        }
                    )
        for a, b in COMPARISONS:
            for field in ("content", "user", "reply", "rotated"):
                effects.append(
                    {
                        "version": v,
                        "before": a,
                        "after": b,
                        "metric": field,
                        **contrast(methods, a, b, field),
                    }
                )
    save(out / "packets.csv", totals)
    save(out / "categories.csv", categories)
    save(out / "effects.csv", effects)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
