"""Only the offline evaluator opens the original and corrected evidence keys."""

import ast
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

import pyarrow.parquet as pq
from clauses import csv_rows
from competing_audit import interval
from identity_slots_dates import verify
from joint_assignment_graph import METHODS
from joint_assignment_pack import ARMS, WIDTHS
from joint_assignment_pairs import STUDY
from measure import files, group_sources, save, unpack
from operation_router_dense import restore_compact
from reader import load
from reopen_source_score import evaluate

BROAD = (*ARMS, "visible")


def evidence(c, selected, method, bank):
    result = defaultdict(list)
    for i, options in enumerate(c["options"]):
        if method == "menu":
            idxs = range(len(options))
        else:
            j = selected[method][i]
            idxs = [] if j is None else [j]
        for j in idxs:
            t, idx, _ = options[j]
            k = "u" + str(t)
            lo, _, text = bank[k][idx][:3]
            body = text[: selected["cap"]]
            result[k].append((lo, lo + len(body), body))
    return ordered(result)


def ordered(result):
    return {k: result[k] for k in sorted(result, key=lambda k: int(k[1:]))}


def summarize(rows, out):
    totals = []
    changes = []
    for width, methods in ((0, (*METHODS, "menu")), *[(n, BROAD) for n in WIDTHS]):
        groups = {
            method: [r for r in rows if r["width"] == width and r["method"] == method]
            for method in methods
        }
        for method, sample in groups.items():
            assert (
                len(sample) == 200
                and sum(x["eligible"] for x in sample) == 783
                and sum(x["groups"] for x in sample) == 2745
            )
            totals.append(
                {
                    "width": width,
                    "method": method,
                    **{
                        k: sum(r[k] for r in sample)
                        for k in (
                            "turns",
                            "hit",
                            "complete",
                            "supported",
                            "correct",
                            "reversed",
                            "ties",
                        )
                    },
                    "mean_pct": round(
                        100 * mean(r["hit"] / r["groups"] for r in sample), 4
                    ),
                }
            )
        pairs = [(m, "joint_turn") for m in methods if m != "joint_turn"]
        if width:
            pairs.append(("expand", "visible"))
        if width == 0:
            pairs.extend([("first_span", "joint_span"), ("independent", "menu")])
        for a, b in pairs:
            for num, den in (
                ("hit", "groups"),
                ("complete", None),
                ("supported", "eligible"),
                ("correct", "possible"),
            ):
                x, y = (
                    {
                        r["name"]: r[num] / (r[den] if den else 1)
                        for r in groups[m]
                        if not den or r[den]
                    }
                    for m in (a, b)
                )
                changes.append(
                    {
                        "width": width,
                        "before": a,
                        "after": b,
                        "metric": num,
                        "delta_pp": round(
                            100 * (mean(y.values()) - mean(x.values())), 4
                        ),
                        **interval(x, y),
                    }
                )
    save(out / "coverage.csv", totals)
    save(out / "coverage-paired.csv", changes)


def police(notes, lines, out):
    truth = {
        r["id"]: r["entity"]
        for r in csv_rows(notes / "temporal-agreement/routes-key.csv")
        if r["origin"] == r["id"]
    }
    old = {
        (r["stage"], r["report"]): r["pick"]
        for r in csv_rows(lines / "vehicles.csv")
        if r["policy"] == "linked"
    }
    counts = defaultdict(Counter)
    for r in csv_rows(out / "vehicles.csv"):
        stage, method, report, pick = (
            r[k] for k in ("stage", "method", "report", "pick")
        )
        if method == "shared":
            assert old[stage, report] == pick
        state = (
            "conflict"
            if pick == "X"
            else "ambiguous"
            if pick == "U"
            else "right"
            if pick == truth[report]
            else "wrong"
        )
        counts[stage, method][state] += 1
    assert (
        len(truth) == 18
        and len(counts) == 4
        and all(sum(c.values()) == 18 for c in counts.values())
    )
    save(
        out / "reports.csv",
        [
            {
                "stage": stage,
                "method": method,
                **{k: c[k] for k in ("right", "wrong", "ambiguous", "conflict")},
            }
            for (stage, method), c in counts.items()
        ],
    )


def score(s, notes, base, axes, lines, out):
    verify(notes, out, "seal.csv", STUDY)
    verify(notes, out, "pack-seal.csv", STUDY)
    verify(notes, out, "fragment-seal.csv", STUDY)
    police(notes, lines, out)
    cases = load(axes / "cases.json")
    saved = load(out / "choices.json")
    expected = {
        (r["name"], int(r["limit"])): r
        for r in csv_rows(axes / "questions.csv")
        if r["method"] == "expand"
    }
    rows = []
    count = 0
    src = s / "beam-full-2026-12-17/sources"
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            raw = batch.to_pylist()[0]
            scope = f"{split}-{int(raw['conversation_id']):02}"
            file = scope + ".json"
            bank = {"u" + k: v for k, v in load(base / "graph" / file)[1].items()}
            packets = load(out / "packets" / file)
            packets.update(
                {
                    k.replace("_expand_", "_visible_"): v
                    for k, v in load(out / "fragments" / file).items()
                }
            )
            corrected = load(base / "corrected" / scope / "rubrics.json")
            turns = list(unpack(raw["chat"]))
            tasks = [
                (cat, q)
                for cat, questions in ast.literal_eval(raw["probing_questions"]).items()
                for q in questions
            ]
            count += len(tasks)
            for i, (cat, q) in enumerate(tasks, 1):
                if cat != "event_ordering":
                    continue
                name = f"{scope}-{i}"
                c = cases[name]
                assert c["q"] == q["question"] and any(
                    x["question"] == q["question"] and x["rubric"] == q["rubric"]
                    for x in corrected[cat]
                )
                groups = group_sources(q, turns)
                for method in (*METHODS, "menu"):
                    selected = evidence(c, saved[name], method, bank)
                    rows.append(
                        {
                            "name": name,
                            "method": method,
                            "width": 0,
                            **evaluate(groups, q["rubric"], selected),
                        }
                    )
                for n in WIDTHS:
                    for method in BROAD:
                        _, selected = restore_compact(
                            bank, packets[f"{name}_{method}_{n}"]
                        )
                        values = evaluate(groups, q["rubric"], ordered(selected))
                        if method == "expand":
                            assert all(
                                int(expected[name, n][k]) == v
                                for k, v in values.items()
                            )
                        else:
                            assert all(
                                int(expected[name, n][k]) == values[k]
                                for k in ("turns", "hit", "complete")
                            )
                        rows.append(
                            {"name": name, "method": method, "width": n, **values}
                        )
    assert len(rows) == 3400 and count == 2000
    save(out / "sources.csv", rows)
    summarize(rows, out)


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
