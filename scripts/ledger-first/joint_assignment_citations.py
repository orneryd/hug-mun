"""Scoring only. Stress the assumption that citations and rubric items have matching indices."""

import ast
import sys
from pathlib import Path
from statistics import mean

import pyarrow.parquet as pq
from clauses import csv_rows
from competing_audit import interval
from identity_slots_dates import verify
from joint_assignment_pairs import STUDY
from joint_assignment_score import evidence
from line_evidence_audit import maximum, words
from measure import files, group_sources, save, unpack
from operation_router_dense import restore_compact
from pair_alignment import data
from reader import load
from timeline_axes import keywords

STAGES = (
    "all",
    "turn192",
    "clip192",
    "turn384",
    "clip384",
    "menu",
    "span192",
    "span384",
    "visible192",
    "visible384",
)


def measure(groups, rubric, lookup, strict):
    edges = []
    for item in rubric:
        terms = words(item) if strict else keywords(item)
        threshold = max(2, (len(terms) + 1) // 2) if strict else 2
        valid = {
            k
            for k, rows in lookup.items()
            if any(len(ws & terms) >= threshold for ws in rows)
        }
        edges.append(
            [
                i
                for i, g in enumerate(groups)
                if any(option and valid.issuperset(option) for option in g)
            ]
        )
    same = sum(i in row for i, row in enumerate(edges))
    return same, maximum(edges)


def summarize(rows, out):
    totals = []
    changes = []
    for aligned in (1, 0):
        for strict in (0, 1):
            sample = [
                r for r in rows if r["aligned"] == aligned and r["strict"] == strict
            ]
            grouped = {k: [r for r in sample if r["stage"] == k] for k in STAGES}
            for stage, part in grouped.items():
                assert len(part) == (108 if aligned else 92)
                totals.append(
                    {
                        "aligned": aligned,
                        "strict": strict,
                        "stage": stage,
                        "questions": len(part),
                        **{
                            k: sum(r[k] for r in part)
                            for k in (
                                "targets",
                                "best",
                                "rotated_targets",
                                "rotated_hits",
                            )
                        },
                        "indexed": sum(r["indexed"] for r in part) if aligned else "",
                    }
                )
            for n in ("192", "384"):
                comparisons = [
                    ("all", "best", "turn" + n, "best"),
                    ("turn" + n, "best", "clip" + n, "best"),
                ]
                comparisons.extend(
                    [
                        ("turn" + n, "best", "span" + n, "best"),
                        ("span" + n, "best", "clip" + n, "best"),
                        ("clip" + n, "best", "visible" + n, "best"),
                    ]
                )
                if aligned:
                    comparisons.append(("clip" + n, "best", "clip" + n, "indexed"))
                for a, x, b, y in comparisons:
                    first, last = (
                        {r["name"]: r[key] / r["targets"] for r in grouped[k]}
                        for k, key in ((a, x), (b, y))
                    )
                    changes.append(
                        {
                            "aligned": aligned,
                            "strict": strict,
                            "before": a + "_" + x,
                            "after": b + "_" + y,
                            "delta_pp": round(
                                100 * (mean(last.values()) - mean(first.values())), 4
                            ),
                            **interval(first, last),
                        }
                    )
    save(out / "ceiling.csv", totals)
    save(out / "losses.csv", changes)


def audit(s, notes, base, axes, out):
    verify(notes, out, "seal.csv", STUDY)
    verify(notes, out, "pack-seal.csv", STUDY)
    verify(notes, out, "fragment-seal.csv", STUDY)
    cases = load(axes / "cases.json")
    saved = load(out / "choices.json")
    expected = {
        (r["name"], int(r["width"])): int(r["supported"])
        for r in csv_rows(out / "sources.csv")
        if r["method"] in ("expand", "menu")
    }
    _, all_items = data(s)
    rotated = {
        k: all_items[(i + 2) % len(all_items)][1]["rubric"]
        for i, (k, _, _) in enumerate(all_items)
    }
    rows = []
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
            fragments = load(out / "fragments" / file)
            turns = list(unpack(raw["chat"]))
            tasks = [
                (cat, q)
                for cat, questions in ast.literal_eval(raw["probing_questions"]).items()
                for q in questions
            ]
            for i, (cat, q) in enumerate(tasks, 1):
                if cat != "event_ordering":
                    continue
                name = f"{scope}-{i}"
                groups = group_sources(q, turns)
                cited = {k for g in groups for opt in g for k in opt}
                ref = q["rubric"]
                aligned = int(len(ref) == len(groups))
                pools = {
                    "all": bank,
                    "menu": evidence(cases[name], saved[name], "menu", bank),
                }
                for n in (192, 384):
                    _, clips = restore_compact(bank, packets[f"{name}_expand_{n}"])
                    pools[f"clip{n}"] = clips
                    pools[f"span{n}"] = {
                        k: [bank[k][j] for j, _, _ in v]
                        for k, v in packets[f"{name}_expand_{n}"].items()
                    }
                    pools[f"visible{n}"] = restore_compact(
                        bank, fragments[f"{name}_expand_{n}"]
                    )[1]
                    pools[f"turn{n}"] = {k: bank[k] for k in clips}
                for stage, current in pools.items():
                    lookup = {
                        k: [keywords(x[2]) for x in current[k]]
                        for k in cited & current.keys()
                    }
                    for strict in (0, 1):
                        index, best = measure(groups, ref, lookup, strict)
                        _, other = measure(groups, rotated[name], lookup, strict)
                        if (
                            aligned
                            and not strict
                            and stage in ("clip192", "clip384", "menu")
                        ):
                            assert index == expected[name, int(stage[4:] or 0)]
                        assert best >= index
                        rows.append(
                            {
                                "name": name,
                                "aligned": aligned,
                                "strict": strict,
                                "stage": stage,
                                "targets": len(ref),
                                "indexed": index if aligned else "",
                                "best": best,
                                "rotated_targets": len(rotated[name]),
                                "rotated_hits": other,
                            }
                        )
    assert len(rows) == 4000
    save(out / "diagnostics.csv", rows)
    summarize(rows, out)


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
