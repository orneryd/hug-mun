"""Offline scoring. Open reference IDs only after packet hashes are locked."""

import ast
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

import pyarrow.parquet as pq
import selective_open_trace as trace
import selective_open_witness as witness
from clauses import csv_rows
from competing_audit import interval
from dual_pack import sources
from identity_slots_dates import verify
from joint_assignment_citations import measure
from joint_assignment_pairs import STUDY as PREVIOUS
from measure import files, group_sources, save, unpack
from pair_alignment import data
from reader import load
from reopen_source_score import evaluate
from selective_open import METHODS, STUDY
from selective_open_graph import unpack_packet
from timeline_axes import keywords
from timeline_axes_search import LIMITS


def paired(rows, before, after, num, den):
    a, b = (
        {r["name"]: r[num] / r[den] for r in rows if r["method"] == m and r[den]}
        for m in (before, after)
    )
    return dict(
        before=before,
        after=after,
        metric=num,
        delta_pp=round(100 * (mean(b.values()) - mean(a.values())), 4),
        **interval(a, b),
    )


def summary(rows, out):
    totals = []
    diffs = []
    for n in LIMITS:
        group = [r for r in rows if r["width"] == n]
        for method in METHODS:
            part = [r for r in group if r["method"] == method]
            assert len(part) == 200
            totals.append(
                dict(
                    width=n,
                    method=method,
                    **{
                        k: sum(r[k] for r in part)
                        for k in (
                            "hit",
                            "groups",
                            "complete",
                            "best",
                            "targets",
                            "strict",
                            "rotated",
                            "other",
                            "indexed",
                            "eligible",
                            "correct",
                            "possible",
                            "reversed",
                            "ties",
                        )
                    },
                    mean_pct=round(
                        100 * mean(r["best"] / r["targets"] for r in part), 4
                    ),
                )
            )
        for before, after in (
            ("clip", "uncertain"),
            ("clip", "cheap"),
            ("clip", "terms"),
            ("cheap", "uncertain"),
            ("terms", "uncertain"),
        ):
            for num, den in (
                ("best", "targets"),
                ("strict", "targets"),
                ("rotated", "other"),
                ("correct", "possible"),
            ):
                diffs.append(dict(width=n, **paired(group, before, after, num, den)))
    save(out / "summary.csv", totals)
    save(out / "paired.csv", diffs)


def suite(rows, out):
    groups = defaultdict(list)
    for r in rows:
        for k in ("all", r["category"]):
            groups[k, r["width"]].append(r)
    result = []
    for (category, n), group in sorted(groups.items()):
        status = Counter(r["status"] for r in group)
        valid = [r for r in group if r["status"] == "valid"]
        for m in METHODS:
            result.append(
                dict(
                    category=category,
                    width=n,
                    method=m,
                    questions=len(group),
                    **{
                        k: status[k]
                        for k in (
                            "absent",
                            "empty",
                            "missing",
                            "ambiguous",
                            "nonuser",
                            "valid",
                        )
                    },
                    refs=sum(r["refs"] for r in valid),
                    present=sum(r["present"] for r in valid),
                    all_present=sum(r["refs"] == r["present"] for r in valid),
                    whole=sum(r[m] for r in valid),
                    all_whole=sum(r[m] == r["refs"] for r in valid),
                )
            )
    assert len(result) == 88 and sum(r["status"] == "valid" for r in rows) == 2888
    save(out / "suite.csv", result)


def score(s, notes, base, out):
    verify(notes, out, "seal.csv", STUDY)
    picks, matrices = witness.controls(notes, out)
    witnesses = []
    expected = {
        (r["name"], r["stage"], int(r["strict"])): r
        for r in csv_rows(notes / PREVIOUS / "diagnostics.csv")
        if r["stage"].startswith("clip")
    }
    _, items = data(s)
    traces = []
    drafts = {k: lines for k, _, lines in items}
    rotated = {
        k: items[(j + 2) % len(items)][1]["rubric"] for j, (k, _, _) in enumerate(items)
    }
    src = s / "beam-full-2026-12-17/sources"
    results = []
    coverage = []
    edits = 0
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            raw = batch.to_pylist()[0]
            scope = f"{split}-{int(raw['conversation_id']):02}"
            file = scope + ".json"
            bank = {"u" + k: v for k, v in load(base / "graph" / file)[1].items()}
            packets = load(out / "packets" / file)
            corrected = load(base / "corrected" / scope / "rubrics.json")
            turns = list(unpack(raw["chat"]))
            index = defaultdict(list)
            for z, t in enumerate(turns, 1):
                index[t["id"]].append(("u" if t["role"] == "user" else "a") + str(z))
            tasks = [
                (cat, q, alt)
                for cat, questions in ast.literal_eval(raw["probing_questions"]).items()
                for q, alt in zip(questions, corrected[cat], strict=True)
            ]
            blind = load(s / "beam-m3-2026-12-17/data" / scope / "blind.json")
            for i, ((cat, q, alt), item) in enumerate(
                zip(tasks, blind, strict=True), 1
            ):
                name = f"{scope}-{i}"
                assert q["question"] == item["question"] == alt["question"]
                edits += q["rubric"] != alt["rubric"]
                status, refs = sources(q.get("source_chat_ids"), index)
                for n in LIMITS:
                    p = packets.pop(f"{name}_{n}")
                    hits = refs & p["ptr"].keys()
                    record = {
                        "name": name,
                        "category": cat,
                        "width": n,
                        "status": status,
                        "refs": len(refs),
                        "present": len(hits),
                    }
                    for m in METHODS:
                        opened = set(p["open"][m])
                        full = set()
                        z = 0
                        for k, parts in p["ptr"].items():
                            for j, a, b in parts:
                                if z in opened or (a == 0 and b == len(bank[k][j][2])):
                                    full.add(k)
                                z += 1
                        record[m] = len(hits & full)
                    coverage.append(record)
                    if cat != "event_ordering":
                        continue
                    assert q["rubric"] == alt["rubric"]
                    groups = group_sources(q, turns)
                    cited = {k for g in groups for opt in g for k in opt}
                    for m in METHODS:
                        _, material = unpack_packet(bank, p, m)
                        ref = q["rubric"]
                        for record in witness.witnesses(
                            material,
                            picks[f"{name}_{n}_{m}"],
                            groups,
                            ref,
                            rotated[name],
                            matrices[name],
                        ):
                            witnesses.append(
                                dict(name=name, width=n, method=m, **record)
                            )
                        traces.extend(
                            trace.trace(
                                name,
                                n,
                                m,
                                material,
                                p["ptr"],
                                bank,
                                picks[f"{name}_{n}_{m}"],
                                groups,
                                ref,
                                drafts[name],
                                matrices[name],
                            )
                        )
                        common = evaluate(groups, ref, material)
                        lookup = {
                            k: [keywords(x[2]) for x in material[k]]
                            for k in cited & material.keys()
                        }
                        index_hits, best = measure(groups, ref, lookup, False)
                        _, strict = measure(groups, ref, lookup, True)
                        _, other = measure(groups, rotated[name], lookup, False)
                        if m == "clip":
                            for flag, score_value in enumerate((best, strict)):
                                previous = expected.pop((name, "clip" + str(n), flag))
                                assert int(previous["best"]) == score_value
                            assert (
                                index_hits == common["supported"]
                                or not common["aligned"]
                            )
                        results.append(
                            dict(
                                name=name,
                                width=n,
                                method=m,
                                **common,
                                targets=len(ref),
                                best=best,
                                strict=strict,
                                rotated=other,
                                other=len(rotated[name]),
                                indexed=index_hits if common["aligned"] else 0,
                            )
                        )
            assert not packets
            print(scope, len(results), flush=True)
    assert (
        len(results) == 1600 and len(coverage) == 4000 and edits == 3 and not expected
    )
    save(out / "ordering.csv", results)
    save(out / "coverage.csv", coverage)
    summary(results, out)
    suite(coverage, out)
    witness.summary(witnesses, out, paired)
    trace.summarize(traces, out)


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
