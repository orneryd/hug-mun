"""Grade sealed source addresses only. Do not send labels to retrieval."""

import ast
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

from clauses import csv_rows
from dual_pack import flatten, sources
from identity_slots_dates import verify
from intact_score import paired
from legend import cost
from measure import group_sources, save
from reader import load
from repeated_content import Content, reference, words
from sequence_score import chronology
from span_read import bag

import contained
from dialogue_pack import ARMS, decode, stream


def assess(s, notes, trace, out, study="dialogue-links"):
    verify(notes, out, "seal.csv", study)
    lookup = Content(s, s / "event-spans-v1", s / "selective-open-v1/trial")
    counts = Counter()
    routing = Counter()
    scores = []
    direct = set()
    trace_rows = []
    for scope, turns, labels, bank, docs, records in stream(s, notes, trace, out, True):
        index = defaultdict(list)
        for i, t in enumerate(turns, 1):
            key = ("u" if t["role"] == "user" else "a") + str(i)
            index[t["id"]].append(key)
        pages = load(out / "pack" / (scope + ".json"))
        tasks = [
            (cat, t) for cat, items in ast.literal_eval(labels).items() for t in items
        ]
        for (cat, t), (name, q, old, meta, cap) in zip(tasks, records, strict=True):
            role, query, rubric, corrected, _ = lookup.targets[name]
            assert (
                cat == role and q == t["question"] and reference(t["rubric"]) == rubric
            )
            _, _, other, alt, _ = lookup.targets[lookup.other[name]]
            status, users = sources(t.get("source_chat_ids"), index)
            counts[status] += 1
            assistants = set()
            if status == "nonuser":
                refs = {index[z][0] for z in flatten(t["source_chat_ids"])}
                assistants = {k for k in refs if k.startswith("a")}
                users = refs - assistants
                assert assistants and all(
                    turns[int(k[1:]) - 1]["role"] == "assistant" for k in assistants
                )
            refs = users | assistants
            # Term availability is restricted to the cited speaker.
            available = words(bank, users) if users else set()
            reply_words = set().union(
                *(bag(turns[int(k[1:]) - 1]["content"]) for k in assistants)
            )
            valid = available | reply_words
            if contained.DIRECT.search(q):
                direct.add(name)
            plan = pages[name]
            layout = decode
            order = meta
            if study.endswith("/contained"):
                layout = contained.decode
                _, order = contained.candidates(contained.core(old, plan["omit"]), meta)
            routing.update(
                questions=1,
                links=meta["live"],
                paths=int(bool(meta["Joint"])),
                flat=int(bool(meta["Flat"])),
                width=plan["width"],
                empty=int(not plan["width"]),
                select=int(plan["select"]),
                rankChanged=int(
                    order["Joint"][: plan["width"]] != order["Flat"][: plan["width"]]
                ),
            )
            routing.update(meta["clips"][k][2] for k in order["Joint"][: plan["width"]])
            views = {}
            for arm in ("history", "flat", "opening", "focused"):
                body, view = layout(bank, old, docs, meta, plan, arm)
                n = cost(body)
                assert len(body) <= 32000 and n <= cap
                views[arm] = (len(body), n, view)
            views["selective"] = views["focused" if plan["select"] else "history"]
            assert views["opening"][0] == views["focused"][0]
            assert views["opening"][2].keys() == views["focused"][2].keys()
            assert all(
                views["opening"][2][k] == v
                for k, v in views["focused"][2].items()
                if k.startswith("u")
            )
            if study.endswith("/contained") and plan["width"]:
                for k, lines in views["history"][2].items():
                    kept = [bag(line[2]) for line in views["focused"][2][k]]
                    assert all(
                        any(bag(line[2]) <= other for other in kept) for line in lines
                    )
            baseline = set(views["history"][2])
            for arm, (chars, n, view) in views.items():
                assert baseline <= view.keys()
                body_terms = words(view, users)
                reply = words(view, assistants)
                hits = body_terms | reply
                row = {
                    "name": name,
                    "category": cat,
                    "arm": arm,
                    "status": status,
                    "chars": chars,
                    "tokens": n,
                    "cap": cap,
                    "complete": int(bool(refs) and refs <= view.keys()),
                    "total": len(refs),
                    "present": len(refs & view.keys()),
                    "assist": len(assistants),
                    "seen": len(assistants & view.keys()),
                }
                if cat == "event_ordering":
                    ordered, possible = chronology(
                        group_sources(t, turns), t["rubric"], view
                    )
                    row.update(
                        ordered=ordered, possible=possible, targets=len(t["rubric"])
                    )
                trace_rows.append(
                    {
                        k: row.get(k, 0)
                        for k in (
                            "name",
                            "arm",
                            "category",
                            "chars",
                            "tokens",
                            "cap",
                            "total",
                            "present",
                            "assist",
                            "seen",
                            "complete",
                            "ordered",
                            "possible",
                            "targets",
                        )
                    }
                )
                for version, goal, contrast in (
                    ("original", rubric, other),
                    ("corrected", corrected, alt),
                ):
                    vals = {}
                    for field, aim, src, found in (
                        ("content", goal, valid, hits),
                        ("user", goal, available, body_terms),
                        ("reply", goal, reply_words, reply),
                        ("unique", goal, reply_words - available, reply),
                        ("contrast", contrast, reply_words, reply),
                    ):
                        wanted = (aim - query) & src
                        if wanted:
                            vals[field] = len(wanted & found) / len(wanted)
                    scores.append(dict(**row, version=version, **vals))
        print(scope, flush=True)
    assert counts == Counter(
        {
            r["status"]: int(r["questions"])
            for r in csv_rows(notes / "source-traces/focused/mapping.csv")
        }
    )
    save(out / "routing.csv", [routing])
    save(out / "detail.csv", trace_rows)
    summarize(out, scores)
    if study == "dialogue-links":
        impact = []
        for version in ("original", "corrected"):
            subset = [
                r for r in scores if r["version"] == version and r["arm"] == "history"
            ]
            chosen = {
                r["name"]: r
                for r in scores
                if r["version"] == version
                and r["arm"] == "focused"
                and r["name"] in direct
            }
            for field in ("content", "user", "reply"):
                changes = {
                    r["name"]: (r[field], chosen.get(r["name"], r)[field])
                    for r in subset
                    if field in r
                }
                impact.append({"version": version, "field": field, **paired(changes)})
        save(out / "direct-terms.csv", impact)


def summarize(out, scores):
    results = []
    comparisons = []
    for version in ("original", "corrected"):
        sample = [r for r in scores if r["version"] == version]
        for subset in ("all", "valid", "nonuser"):
            items = [
                r
                for r in sample
                if r["status"]
                in (("valid", "nonuser") if subset == "all" else (subset,))
            ]
            for m in ARMS:
                part = [r for r in items if r["arm"] == m]
                row = {"version": version, "subset": subset, "arm": m, "n": len(part)}
                for key in ("complete", "total", "present", "assist", "seen"):
                    row[key] = sum(r[key] for r in part)
                for key in ("content", "user", "reply", "unique", "contrast"):
                    vals = [r[key] for r in part if key in r]
                    row[key + "_n"] = len(vals)
                    row[key] = mean(vals) if vals else ""
                results.append(row)
            for metric in (
                "complete",
                "content",
                "user",
                "reply",
                "unique",
                "contrast",
            ):
                for a, b in (
                    ("history", "focused"),
                    ("history", "selective"),
                    ("opening", "focused"),
                    ("flat", "focused"),
                ):

                    def values(arm, items=items, metric=metric):
                        return {
                            r["name"]: r[metric]
                            for r in items
                            if r["arm"] == arm and metric in r
                        }

                    left, right = values(a), values(b)
                    assert left.keys() == right.keys()
                    if left:
                        comparisons.append(
                            dict(
                                version=version,
                                subset=subset,
                                metric=metric,
                                before=a,
                                after=b,
                                **paired({k: (left[k], right[k]) for k in left}),
                            )
                        )
    save(out / "sources.csv", results)
    save(out / "contrasts.csv", comparisons)
    order = []
    costs = []
    groups = []
    for arm in ARMS:
        part = [r for r in scores if r["arm"] == arm and r["version"] == "original"]
        assert len(part) == 2000
        costs.append(
            {
                "arm": arm,
                "n": len(part),
                "chars": max(r["chars"] for r in part),
                "tokens": sum(r["tokens"] for r in part),
                "over": max(r["tokens"] - r["cap"] for r in part),
            }
        )
        for cat in sorted({r["category"] for r in part}):
            rows = [r for r in part if r["category"] == cat and r["total"]]
            groups.append(
                {
                    "category": cat,
                    "arm": arm,
                    "mapped": len(rows),
                    "with_reply": sum(bool(r["assist"]) for r in rows),
                    "complete": sum(r["complete"] for r in rows),
                    "complete_reply": sum(r["complete"] for r in rows if r["assist"]),
                }
            )
        rows = [r for r in part if "ordered" in r]
        assert len(rows) == 200
        order.append(
            {
                "arm": arm,
                "n": len(rows),
                "targets": sum(r["targets"] for r in rows),
                "possible": sum(r["possible"] for r in rows),
                "ordered": sum(r["ordered"] for r in rows),
                "full": sum(r["ordered"] == r["targets"] for r in rows),
            }
        )
    assert order[0]["ordered"] == 769 and order[0]["full"] == 8
    save(out / "ordering.csv", order)
    save(out / "budget.csv", costs)
    save(out / "groups.csv", groups)


if __name__ == "__main__":
    assess(*map(Path, sys.argv[1:]))
