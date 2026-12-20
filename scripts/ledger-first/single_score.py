"""Post-lock comparison, keeping historical draft alignments fixed."""

import json
import sys
from collections import defaultdict
from contextlib import closing
from pathlib import Path

from clauses import csv_rows
from identity_slots_dates import verify
from joint_assignment_citations import measure
from layout_audit import compare
from measure import save
from reader import load
from role_match_score import records, report_scores
from single_audit import audit, reachable
from single_event import OLD, STUDY
from single_graph import MODES
from timeline_axes import clean, keywords
from timeline_axes_score import align, fixed


def historic(s, notes, axes, orders):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "beam-full"))
    from finish import Cache
    from judge import Judge, tasks
    from judge import load as evaluator

    root = s / "beam-m3-2026-12-17/events"
    env = evaluator(s / "beam-full-2026-12-17/upstream")
    cache = Cache(root)
    old = {r["name"]: r for r in csv_rows(notes / OLD / "aligned.csv")}
    cases = load(axes / "cases.json")
    results = {}
    with closing(cache.conn):
        for f in sorted((root / "data").glob("*/answers.json")):
            for loc, i, cat, q, answer in tasks(f.parent):
                if cat != "event_ordering":
                    continue
                name = f"{loc.name}-{i + 1}"
                assert (
                    cases[name]["lines"] == list(map(clean, answer.split("\n")))
                    and cases[name]["q"] == q["question"]
                )
                raw, ref, canon = align(
                    env, Judge(cache, f"{loc.name}-{i:02}"), q, answer
                )
                assert raw == load(loc / f"{i:02}.json")["evaluation"]
                row = old.pop(name)
                assert float(row["draft"]) == raw["tau_norm"]
                scores = {"draft": raw["tau_norm"], "grouped": float(row["qwen"])}
                for mode in MODES:
                    perm = list(map(int, orders[name, mode]["order"].split()))
                    scores[mode] = fixed(env, ref, canon, perm)
                results[name] = ref, canon, scores
    assert not old and len(results) == 200
    return results


def score(s, notes, base, packets, axes, out):
    verify(notes, out, "inputs-lock.csv", STUDY)
    verify(notes, out, "lock.csv", STUDY)
    report_scores(notes, out, "report-links.csv", MODES)
    orders = {(r["name"], r["mode"]): r for r in csv_rows(out / "orders.csv")}
    past = historic(s, notes, axes, orders)
    items = defaultdict(list)
    choices = load(out / "items.json")
    decisions = (out / "decisions.jsonl").read_text().splitlines()
    for (name, j, parent, opts, _), line in zip(choices, decisions, strict=True):
        addr = json.loads(line)[1][1][1]
        selected = [x for x in opts if x[:3] == addr]
        assert len(selected) == int(bool(addr))
        items[name].append((parent[:1], opts[:1], selected, opts))
    rows = []
    details = []
    reachable(out, items)
    totals = defaultdict(lambda: [0, 0, 0, 0])
    for name, cat, width, _, _, bank, _, groups, targets in records(s, base, packets):
        if width != 192:
            continue
        counts = totals[cat]
        counts[0] += 1
        if name in items:
            counts[1] += 1
            counts[2] += len(items[name])
            counts[3] += sum(bool(r[2]) for r in items[name])
        if cat != "event_ordering":
            continue
        ref, canon, scores = past.pop(name)
        assert ref == targets and len(canon) == len(items[name])
        row = {
            "name": name,
            "targets": len(ref),
            "lines": len(canon),
            "matched": sum(x in ref for x in canon),
            **scores,
        }
        for m, mode in enumerate((*MODES, "menu")):
            seen = defaultdict(list)
            assigned = 0
            paired = 0
            for j, options in enumerate(items[name]):
                if options[m]:
                    assigned += 1
                    paired += int(canon[j] in ref)
                for t, a, b, txt in options[m]:
                    k = "u" + str(t)
                    assert any(
                        lo <= a < b <= hi and raw[a - lo : b - lo] == txt
                        for lo, hi, raw, *_ in bank[k]
                    )
                    seen[k].append(keywords(txt))
            if mode != "menu":
                assert int(orders[name, mode]["assigned"]) == assigned
            row[mode + "_links"] = assigned
            row[mode + "_matched"] = paired
            row[mode + "_support"] = measure(groups, targets, seen, True)[1]
        details.extend(audit(name, bank, groups, targets, canon, items[name]))
        rows.append(row)
    assert not past and len(rows) == 200 and sum(t[0] for t in totals.values()) == 2000
    save(out / "scores.csv", rows)
    save(out / "audit.csv", details)
    save(
        out / "route.csv",
        [
            {"category": cat, "questions": n, "routed": r, "lines": l, "chosen": c}
            for cat, (n, r, l, c) in sorted(totals.items())
        ],
    )
    changes = []
    for a, b in (
        ("rank", "single"),
        ("parent", "rank"),
        ("draft", "single"),
        ("grouped", "single"),
    ):
        for metric in ("order", "support") if a in MODES else ("order",):

            def value(row, k, metric=metric):
                return (
                    row[k]
                    if metric == "order"
                    else row[k + "_support"] / row["targets"]
                )

            pairs = {r["name"]: (value(r, a), value(r, b)) for r in rows}
            changes.append(
                {"baseline": a, "arm": b, "metric": metric, **compare(pairs)}
            )
    save(out / "changes.csv", changes)


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
